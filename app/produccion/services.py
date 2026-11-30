"""Reglas del flujo de órdenes. Único lugar donde una orden cambia de estado.

Cada operación: verifica permisos (SEG-01), bloquea la fila (SELECT … FOR UPDATE)
y registra un Evento en la misma transacción (RF14).
"""
import hashlib

from django.core.exceptions import ValidationError
from django.db import transaction

from cuentas import permisos
from cuentas.models import ROLES_CON_AREA, Rol, Usuario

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


CAMPOS_EDITABLES = ("tipo", "producto", "cantidad", "tecnica", "materiales", "fecha_entrega", "ficha")


def _valor_evento(valor):
    if hasattr(valor, "isoformat"):
        return valor.isoformat()
    if isinstance(valor, (int, str, dict)):
        return valor
    return str(valor)


@transaction.atomic
def editar_orden(orden, usuario, datos):
    """Actualiza los datos de la ficha de una orden y registra los cambios (HU01, T16)."""
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.EDITAR_ORDEN, orden)
    if orden.estado == Estado.TERMINADA:
        raise ValidationError("No se puede editar una orden terminada.")
    if orden.estado != Estado.PENDIENTE_LIBERACION and "tipo" in datos and datos["tipo"].pk != orden.tipo_id:
        raise ValidationError("No se puede cambiar el tipo de trabajo una vez liberada la orden.")

    cambios = {}
    actualizados = []
    for campo in CAMPOS_EDITABLES:
        if campo not in datos:
            continue
        nuevo = datos[campo]
        actual = getattr(orden, campo)
        if nuevo != actual:
            cambios[campo] = {"antes": _valor_evento(actual), "despues": _valor_evento(nuevo)}
            setattr(orden, campo, nuevo)
            actualizados.append(campo)

    if actualizados:
        orden.save(update_fields=[*actualizados, "actualizada_en"])
        _evento(orden, usuario, Evento.Accion.EDITADA, orden.etapa_actual, orden.etapa_actual, **cambios)
    return orden


@transaction.atomic
def liberar(orden, usuario):
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.LIBERAR, orden)
    if orden.estado != Estado.PENDIENTE_LIBERACION:
        raise ValidationError("Solo se pueden liberar órdenes pendientes de liberación.")
    if not orden.disenos.filter(estado=EstadoDiseno.ACEPTADA).exists():  # HU05 CA3
        raise ValidationError("No se puede liberar: falta el diseño aceptado por el cliente.")
    primera = orden.tipo.primera_etapa()
    if primera is None:
        raise ValidationError("El tipo de trabajo no tiene etapas configuradas.")
    orden.estado, orden.etapa_actual, orden.asignado_a = Estado.EN_PRODUCCION, primera, None
    orden.save(update_fields=["estado", "etapa_actual", "asignado_a", "actualizada_en"])
    _evento(orden, usuario, Evento.Accion.LIBERADA, None, primera,
            estado={"antes": Estado.PENDIENTE_LIBERACION, "despues": Estado.EN_PRODUCCION})
    return orden


@transaction.atomic
def tomar(orden, usuario):
    """El trabajador se hace responsable de la etapa actual (RF07, HU03 CA3)."""
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.AVANZAR, orden)
    if orden.estado != Estado.EN_PRODUCCION:
        raise ValidationError("La orden no está en producción.")
    _no_detenida(orden)
    if orden.asignado_a_id == usuario.pk:
        return orden
    if orden.asignado_a_id is not None:
        raise ValidationError("Otra persona ya tomó esta tarea.")
    orden.asignado_a = usuario
    orden.save(update_fields=["asignado_a", "actualizada_en"])
    _evento(orden, usuario, Evento.Accion.TOMADA, orden.etapa_actual, orden.etapa_actual)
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
    if orden.asignado_a_id not in (None, usuario.pk) and usuario.rol not in (Rol.ADMIN, Rol.COORDINACION):
        raise ValidationError("Esta tarea la tomó otra persona.")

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
        raise ValidationError(f"La orden está detenida ({orden.motivo_detencion}). Coordinación debe reanudarla.")


# --- Prioridad (HU02 CA2) ---

def personas_del_area(area_id):
    """Operarios y diseñadores activos del área: a quienes se puede asignar una orden."""
    return Usuario.objects.filter(is_active=True, rol__in=ROLES_CON_AREA, area_id=area_id).order_by("first_name", "username")


@transaction.atomic
def priorizar(orden, usuario, persona_id):
    """Marca la orden como prioritaria (queda primera en las colas) y la asigna a una
    persona del área de su etapa actual, que la ve como su trabajo en curso."""
    orden = _bloquear(orden)
    permisos.exigir(usuario, permisos.PRIORIZAR, orden)
    if orden.estado != Estado.EN_PRODUCCION:
        raise ValidationError("Solo se priorizan órdenes en producción.")
    try:
        persona = personas_del_area(orden.etapa_actual.area_id).get(pk=int(persona_id))
    except (TypeError, ValueError, Usuario.DoesNotExist):
        raise ValidationError("Elija a una persona del área de la etapa actual.")
    antes = orden.asignado_a
    orden.prioritaria, orden.asignado_a = True, persona
    orden.save(update_fields=["prioritaria", "asignado_a", "actualizada_en"])
    _evento(orden, usuario, Evento.Accion.PRIORIZADA, orden.etapa_actual, orden.etapa_actual,
            asignado={"antes": str(antes or "—"), "despues": str(persona)})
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
        raise ValidationError("El diseño solo se cambia antes de liberar la orden.")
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


def _resolver_diseno(orden, usuario, accion, desde, hasta, aprobado, comentario):
    orden = _bloquear(orden)
    permisos.exigir(usuario, accion, orden)
    version = orden.disenos.filter(estado=desde).first()
    if version is None:
        raise ValidationError("No hay una versión de diseño esperando esta revisión.")
    comentario = (comentario or "").strip()[:1000]
    if not aprobado and not comentario:
        raise ValidationError("Escriba qué se debe corregir para que Diseño suba una nueva versión.")
    version.estado = hasta if aprobado else EstadoDiseno.RECHAZADA
    version.comentario = comentario
    version.save(update_fields=["estado", "comentario"])
    if not aprobado:
        tipo_evento = Evento.Accion.DISENO_RECHAZADO
    elif hasta == EstadoDiseno.VALIDADA:
        tipo_evento = Evento.Accion.DISENO_VALIDADO
    else:
        tipo_evento = Evento.Accion.DISENO_ACEPTADO
    _evento(orden, usuario, tipo_evento, version=version.numero, comentario=comentario)
    return orden


@transaction.atomic
def validar_diseno(orden, usuario, aprobado, comentario=""):
    """Coordinación revisa la versión antes de enviarla al cliente (supuesto S1)."""
    return _resolver_diseno(orden, usuario, permisos.VALIDAR_DISENO,
                            EstadoDiseno.POR_VALIDAR, EstadoDiseno.VALIDADA, aprobado, comentario)


@transaction.atomic
def respuesta_cliente(orden, usuario, aprobado, comentario=""):
    """Ventas registra si el cliente aceptó la versión validada (cambio C5)."""
    return _resolver_diseno(orden, usuario, permisos.ACEPTAR_DISENO,
                            EstadoDiseno.VALIDADA, EstadoDiseno.ACEPTADA, aprobado, comentario)
