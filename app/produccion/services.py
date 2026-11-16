"""Reglas del flujo de órdenes. Único lugar donde una orden cambia de estado.

Cada operación: verifica permisos (SEG-01), bloquea la fila (SELECT … FOR UPDATE)
y registra un Evento en la misma transacción (RF14).
"""
import hashlib

from django.core.exceptions import ValidationError
from django.db import transaction

from cuentas import permisos
from cuentas.models import Rol, Usuario

from .models import Evento, Orden, VersionDiseno, validar_archivo_diseno

Estado = Orden.Estado
EstadoDiseno = VersionDiseno.Estado


def _evento(orden, usuario, accion, origen=None, destino=None, **detalle):
    Evento.objects.create(
        orden=orden, usuario=usuario, accion=accion, etapa_origen=origen, etapa_destino=destino, detalle=detalle
    )


def _bloquear(orden):
    # Se bloquea solo la fila de la orden; la etapa se lee con el JOIN.
    return Orden.objects.select_for_update(of=("self",)).select_related("etapa_actual").get(pk=orden.pk)


@transaction.atomic
def crear_orden(usuario, datos):
    permisos.exigir(usuario, permisos.CREAR_ORDEN)
    orden = Orden.objects.create(creada_por=usuario, **datos)
    orden.codigo = f"OT-{orden.pk:04d}"
    orden.save(update_fields=["codigo"])
    _evento(orden, usuario, Evento.Accion.CREADA, estado=orden.estado)
    return orden


def _pasar_a_produccion(orden, usuario):
    """La orden entra a su primera etapa sin asignar: la líder elige quién la hace (R-05).

    Se llama dentro de la transacción de `respuesta_cliente`, con la fila ya bloqueada.
    """
    primera = orden.tipo.primera_etapa()
    if primera is None:
        raise ValidationError("El tipo de trabajo no tiene etapas configuradas.")
    orden.estado, orden.etapa_actual, orden.asignado_a = Estado.EN_PRODUCCION, primera, None
    orden.save(update_fields=["estado", "etapa_actual", "asignado_a", "actualizada_en"])
    _evento(orden, usuario, Evento.Accion.LIBERADA, None, primera,
            estado={"antes": Estado.PENDIENTE_LIBERACION, "despues": Estado.EN_PRODUCCION})
    return orden


@transaction.atomic
def avanzar(orden, usuario, etapa_esperada_id):
    """Termina la etapa actual y pasa a la siguiente o deja la orden Terminada (RF06).

    `etapa_esperada_id` es la etapa que el usuario veía en pantalla: si otra
    persona ya avanzó la orden, se rechaza en vez de saltar una etapa (CP-16).
    """
    permisos.exigir(usuario, permisos.AVANZAR)  # rol, antes de leer el estado
    orden = _bloquear(orden)
    try:
        esperada = int(etapa_esperada_id)
    except (TypeError, ValueError):
        raise ValidationError("Solicitud inválida.")
    if orden.estado != Estado.EN_PRODUCCION or orden.etapa_actual_id != esperada:
        raise ValidationError("La orden ya fue avanzada por otra persona. Revise su estado actual.")
    permisos.exigir(usuario, permisos.AVANZAR, orden)  # área
    _no_detenida(orden)
    if usuario.rol == Rol.OPERARIO and orden.asignado_a_id != usuario.pk:  # solo lo asignado (R-05)
        if orden.asignado_a_id is None:
            raise ValidationError("La líder de producción aún no asigna esta etapa.")
        raise ValidationError("Esta etapa está asignada a otra persona.")

    origen = orden.etapa_actual
    destino = origen.siguiente()
    if destino:
        orden.etapa_actual, accion = destino, Evento.Accion.AVANZADA
    else:
        orden.etapa_actual, orden.estado, accion = None, Estado.TERMINADA, Evento.Accion.TERMINADA
    orden.asignado_a = None
    orden.save(update_fields=["etapa_actual", "estado", "asignado_a", "actualizada_en"])
    _evento(orden, usuario, accion, origen, destino)
    return orden


def _no_detenida(orden):
    if orden.detenida:
        raise ValidationError(f"La orden está detenida ({orden.motivo_detencion}). La líder de producción debe reanudarla.")


# --- Asignación y prioridad (HU02; R-05) ---

def personas_del_area(area_id):
    """Operarios activos del área: a quienes la líder puede asignar la etapa actual."""
    return Usuario.objects.filter(is_active=True, rol=Rol.OPERARIO, area_id=area_id).order_by("first_name", "username")


@transaction.atomic
def asignar(orden, usuario, persona_id, prioritaria=False):
    """La líder asigna la etapa actual a un operario del área, que la ve en Mi área.

    Si se marca como prioritaria, queda primera en las colas (HU02 CA2).
    """
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.ASIGNAR, orden)
    if orden.estado != Estado.EN_PRODUCCION:
        raise ValidationError("Solo se asignan órdenes en producción.")
    try:
        persona = personas_del_area(orden.etapa_actual.area_id).get(pk=int(persona_id))
    except (TypeError, ValueError, Usuario.DoesNotExist):
        raise ValidationError("Elija a un operario del área de la etapa actual.")
    antes = orden.asignado_a
    orden.asignado_a, orden.prioritaria = persona, orden.prioritaria or bool(prioritaria)
    orden.save(update_fields=["prioritaria", "asignado_a", "actualizada_en"])
    _evento(orden, usuario, Evento.Accion.ASIGNADA, orden.etapa_actual, orden.etapa_actual,
            asignado={"antes": str(antes or "—"), "despues": str(persona)}, prioritaria=orden.prioritaria)
    return orden


# --- Detener y reanudar (HU04; supuestos S2 y S3) ---

@transaction.atomic
def detener(orden, usuario, motivo):
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.DETENER, orden)
    if orden.estado != Estado.EN_PRODUCCION:
        raise ValidationError("Solo se detienen órdenes en producción.")
    if orden.detenida:
        raise ValidationError("La orden ya está detenida.")
    motivo = (motivo or "").strip()[:500]
    if not motivo:
        raise ValidationError("Escriba por qué detiene el trabajo.")
    orden.motivo_detencion = motivo
    orden.save(update_fields=["motivo_detencion", "actualizada_en"])
    _evento(orden, usuario, Evento.Accion.DETENIDA, orden.etapa_actual, orden.etapa_actual, motivo=motivo)
    return orden


@transaction.atomic
def reanudar(orden, usuario):
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.REANUDAR, orden)
    if not orden.detenida:
        raise ValidationError("La orden no está detenida.")
    motivo, orden.motivo_detencion = orden.motivo_detencion, ""
    orden.save(update_fields=["motivo_detencion", "actualizada_en"])
    _evento(orden, usuario, Evento.Accion.REANUDADA, orden.etapa_actual, orden.etapa_actual, motivo_anterior=motivo)
    return orden


# --- Diseño y aceptación (HU05) ---

def _sha256(archivo):
    h = hashlib.sha256()
    for trozo in archivo.chunks():
        h.update(trozo)
    archivo.seek(0)
    return h.hexdigest()


@transaction.atomic
def subir_diseno(orden, usuario, archivo):
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.SUBIR_DISENO, orden)
    if orden.estado != Estado.PENDIENTE_LIBERACION:
        raise ValidationError("El diseño solo se cambia antes de que la orden pase a producción.")
    if orden.disenos.filter(estado__in=VersionDiseno.ABIERTAS).exists():
        raise ValidationError("Ya hay una versión en revisión o aceptada.")
    if not archivo:
        raise ValidationError("Seleccione un archivo.")
    validar_archivo_diseno(archivo)
    version = VersionDiseno.objects.create(
        orden=orden, numero=orden.disenos.count() + 1, archivo=archivo,
        nombre_original=archivo.name[-255:], sha256=_sha256(archivo), subida_por=usuario,
    )
    _evento(orden, usuario, Evento.Accion.DISENO_SUBIDO, version=version.numero, archivo=version.nombre_original)
    return orden


@transaction.atomic
def respuesta_cliente(orden, usuario, aprobado, comentario=""):
    """Ventas registra si el cliente aceptó el diseño (C5). Si lo aceptó, el sistema ingresa la orden a producción (R-05); si pidió cambios, Diseño sube una versión nueva."""
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.ACEPTAR_DISENO, orden)
    version = orden.disenos.filter(estado=EstadoDiseno.POR_VALIDAR).first()
    if version is None or orden.estado != Estado.PENDIENTE_LIBERACION:
        raise ValidationError("No hay una versión de diseño esperando la respuesta del cliente.")
    comentario = (comentario or "").strip()[:1000]
    if not aprobado and not comentario:
        raise ValidationError("Escriba qué pidió cambiar el cliente para que Diseño suba una nueva versión.")
    version.estado = EstadoDiseno.ACEPTADA if aprobado else EstadoDiseno.RECHAZADA
    version.comentario = comentario
    version.save(update_fields=["estado", "comentario"])
    accion = Evento.Accion.DISENO_ACEPTADO if aprobado else Evento.Accion.DISENO_RECHAZADO
    _evento(orden, usuario, accion, version=version.numero, comentario=comentario)
    if aprobado:
        _pasar_a_produccion(orden, usuario)
    return orden
