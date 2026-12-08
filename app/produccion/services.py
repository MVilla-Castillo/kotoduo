import hashlib

from django.core.exceptions import ValidationError
from django.db import transaction

from cuentas import permisos
from cuentas.models import Rol, Usuario

from .models import Evento, Orden, VersionDiseno, validar_archivo_diseno

Estado = Orden.Estado
Accion = Evento.Accion


def registrar(orden, usuario, accion, detalle=None, origen=None, destino=None):
    Evento.objects.create(
        orden=orden, usuario=usuario, accion=accion,
        detalle=detalle or {}, etapa_origen=origen, etapa_destino=destino,
    )


def bloquear(orden):
    return Orden.objects.select_for_update().get(pk=orden.pk)


def como_texto(valor):
    if valor in ("", None, {}):
        return "—"
    if isinstance(valor, dict):
        return ", ".join(f"{dato}: {texto}" for dato, texto in valor.items())
    return str(valor)


def operarios_del_area(area_id):
    return Usuario.objects.filter(is_active=True, rol=Rol.OPERARIO, area_id=area_id)


def sigue_en_la_orden(operario, etapa):
    if operario is None or etapa is None:
        return False
    return operarios_del_area(etapa.area_id).filter(pk=operario.pk).exists()


@transaction.atomic
def crear_orden(usuario, datos):
    permisos.exigir(usuario, permisos.CREAR_ORDEN)
    orden = Orden.objects.create(creada_por=usuario, **datos)
    orden.codigo = f"OT-{orden.pk:04d}"
    orden.save(update_fields=["codigo"])
    registrar(orden, usuario, Accion.CREADA, {"Estado": orden.get_estado_display()})
    return orden


@transaction.atomic
def editar_orden(orden, usuario, datos):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.EDITAR_ORDEN, orden)
    if orden.estado == Estado.TERMINADA:
        raise ValidationError("Una orden terminada no se edita.")
    if datos["tipo"] != orden.tipo and orden.estado != Estado.ESPERANDO_DISENO:
        raise ValidationError("El tipo de trabajo solo se cambia antes de pasar a producción.")
    cambios = {}
    for campo, nuevo in datos.items():
        antes = getattr(orden, campo)
        if antes != nuevo:
            nombre = Orden._meta.get_field(campo).verbose_name.capitalize()
            cambios[nombre] = f"{como_texto(antes)} → {como_texto(nuevo)}"
            setattr(orden, campo, nuevo)
    if cambios:
        orden.save()
        registrar(orden, usuario, Accion.EDITADA, cambios)
    return orden


def sha256(archivo):
    resumen = hashlib.sha256()
    for parte in archivo.chunks():
        resumen.update(parte)
    archivo.seek(0)
    return resumen.hexdigest()


@transaction.atomic
def subir_diseno(orden, usuario, archivo):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.SUBIR_DISENO, orden)
    if orden.estado != Estado.ESPERANDO_DISENO:
        raise ValidationError("El diseño solo se cambia antes de que la orden pase a producción.")
    if orden.disenos.filter(estado__in=VersionDiseno.ABIERTAS).exists():
        raise ValidationError("Ya hay una versión esperando al cliente o aceptada.")
    if not archivo:
        raise ValidationError("Seleccione un archivo.")
    validar_archivo_diseno(archivo)
    version = VersionDiseno.objects.create(
        orden=orden, numero=orden.disenos.count() + 1, archivo=archivo,
        nombre_original=archivo.name, sha256=sha256(archivo), subida_por=usuario,
    )
    registrar(orden, usuario, Accion.DISENO_SUBIDO, {"Versión": version.numero, "Archivo": version.nombre_original})
    return orden


@transaction.atomic
def respuesta_cliente(orden, usuario, aceptado, comentario=""):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.ACEPTAR_DISENO, orden)
    version = orden.disenos.filter(estado=VersionDiseno.Estado.ESPERANDO).first()
    if version is None or orden.estado != Estado.ESPERANDO_DISENO:
        raise ValidationError("No hay un diseño esperando la respuesta del cliente.")
    comentario = (comentario or "").strip()
    if not aceptado and not comentario:
        raise ValidationError("Escriba qué cambios pidió el cliente.")
    version.estado = VersionDiseno.Estado.ACEPTADA if aceptado else VersionDiseno.Estado.RECHAZADA
    version.comentario = comentario
    version.save(update_fields=["estado", "comentario"])
    accion = Accion.DISENO_ACEPTADO if aceptado else Accion.DISENO_RECHAZADO
    registrar(orden, usuario, accion, {"Versión": version.numero, "Comentario": comentario})
    if aceptado:
        pasar_a_produccion(orden, usuario)
    return orden


def pasar_a_produccion(orden, usuario):
    primera = orden.tipo.etapas.first()
    if primera is None:
        raise ValidationError("El tipo de trabajo no tiene etapas configuradas.")
    orden.estado = Estado.EN_PRODUCCION
    orden.etapa_actual = primera
    orden.asignado_a = None
    orden.save()
    registrar(orden, usuario, Accion.A_PRODUCCION, {"Estado": "Esperando diseño → En producción"}, None, primera)


@transaction.atomic
def asignar(orden, usuario, operario_id, prioritaria=False):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.ASIGNAR, orden)
    if orden.estado != Estado.EN_PRODUCCION:
        raise ValidationError("Solo se asignan órdenes en producción.")
    operario = None
    if str(operario_id).isdigit():
        operario = operarios_del_area(orden.etapa_actual.area_id).filter(pk=operario_id).first()
    if operario is None:
        raise ValidationError("Elija un operario del área de la etapa actual.")
    antes = orden.asignado_a
    orden.asignado_a = operario
    orden.motivo_cambio = ""
    if prioritaria:
        orden.prioritaria = True
    orden.save()
    detalle = {"Asignada a": f"{como_texto(antes)} → {operario}", "Prioritaria": "Sí" if orden.prioritaria else "No"}
    registrar(orden, usuario, Accion.ASIGNADA, detalle, orden.etapa_actual)
    return orden


@transaction.atomic
def avanzar(orden, usuario, etapa_vista_id):
    permisos.exigir(usuario, permisos.AVANZAR)
    orden = bloquear(orden)
    if orden.estado != Estado.EN_PRODUCCION or str(orden.etapa_actual_id) != str(etapa_vista_id):
        raise ValidationError("La orden ya fue avanzada por otra persona. Revise su estado actual.")
    permisos.exigir(usuario, permisos.AVANZAR, orden)
    if orden.detenida:
        raise ValidationError("La orden está detenida. La líder de producción debe reanudarla.")
    if usuario.rol == Rol.OPERARIO and orden.asignado_a_id != usuario.pk:
        raise ValidationError("Esta etapa no está asignada a usted.")
    origen = orden.etapa_actual
    destino = origen.siguiente()
    antes = orden.asignado_a
    orden.etapa_actual = destino
    if not sigue_en_la_orden(antes, destino):
        orden.asignado_a = None
        orden.motivo_cambio = ""
    if destino is None:
        orden.estado = Estado.TERMINADA
    orden.save()
    detalle = {"Asignada a": f"{como_texto(antes)} → {como_texto(orden.asignado_a)}"}
    registrar(orden, usuario, Accion.AVANZADA if destino else Accion.TERMINADA, detalle, origen, destino)
    return orden


@transaction.atomic
def pedir_cambio(orden, usuario, motivo):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.PEDIR_CAMBIO, orden)
    if orden.estado != Estado.EN_PRODUCCION or orden.asignado_a_id != usuario.pk:
        raise ValidationError("Este trabajo no está asignado a usted.")
    if orden.motivo_cambio:
        raise ValidationError("Ya pidió el cambio de operario para este trabajo.")
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValidationError("Escriba por qué pide el cambio de operario.")
    orden.motivo_cambio = motivo
    orden.save()
    registrar(orden, usuario, Accion.CAMBIO_PEDIDO, {"Motivo": motivo}, orden.etapa_actual)
    return orden


@transaction.atomic
def detener(orden, usuario, motivo):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.DETENER, orden)
    if orden.estado != Estado.EN_PRODUCCION:
        raise ValidationError("Solo se detienen órdenes en producción.")
    if orden.detenida:
        raise ValidationError("La orden ya está detenida.")
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValidationError("Escriba por qué detiene el trabajo.")
    orden.motivo_detencion = motivo
    orden.save()
    registrar(orden, usuario, Accion.DETENIDA, {"Motivo": motivo}, orden.etapa_actual)
    return orden


@transaction.atomic
def reanudar(orden, usuario):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.REANUDAR, orden)
    if not orden.detenida:
        raise ValidationError("La orden no está detenida.")
    motivo = orden.motivo_detencion
    orden.motivo_detencion = ""
    orden.save()
    registrar(orden, usuario, Accion.REANUDADA, {"Motivo resuelto": motivo}, orden.etapa_actual)
    return orden
