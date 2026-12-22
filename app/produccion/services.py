import hashlib

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q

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


UNICA_PERSONA = " (única persona del área)"


def operarios_activos():
    return Usuario.objects.filter(is_active=True, rol=Rol.OPERARIO).order_by("username")


def operarios_del_area(area_id):
    return operarios_activos().filter(area_id=area_id)


def unico_operario(etapa):
    if etapa is None:
        return None
    operarios = list(operarios_del_area(etapa.area_id)[:2])
    if len(operarios) == 1:
        return operarios[0]
    return None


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
    if orden.estado in Orden.CERRADAS:
        raise ValidationError("Una orden terminada o anulada no se edita.")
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
        raise ValidationError("Ya hay una versión esperando al cliente o aceptada. Espere la respuesta del cliente.")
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
        raise ValidationError("No hay un diseño esperando la respuesta del cliente. Diseño debe subir una versión.")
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
        raise ValidationError("El tipo de trabajo no tiene etapas. Pida a Administración que configure la ruta.")
    orden.estado = Estado.EN_PRODUCCION
    orden.etapa_actual = primera
    orden.asignado_a = unico_operario(primera)
    orden.save()
    detalle = {"Estado": "Esperando diseño → En producción"}
    if orden.asignado_a:
        detalle["Asignada a"] = f"{orden.asignado_a}{UNICA_PERSONA}"
    registrar(orden, usuario, Accion.A_PRODUCCION, detalle, None, primera)


@transaction.atomic
def asignar(orden, usuario, operario_id):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.ASIGNAR, orden)
    if orden.estado != Estado.EN_PRODUCCION:
        raise ValidationError("Solo se asignan órdenes en producción.")
    operario = None
    if str(operario_id).isdigit():
        operario = operarios_del_area(orden.etapa_actual.area_id).filter(pk=operario_id).first()
    if operario is None:
        raise ValidationError("Elija un operario del área de la etapa actual.")
    if operario == orden.asignado_a and not orden.motivo_cambio:
        return orden
    antes = orden.asignado_a
    orden.asignado_a = operario
    orden.motivo_cambio = ""
    orden.save()
    detalle = {"Asignada a": f"{como_texto(antes)} → {operario}"}
    registrar(orden, usuario, Accion.ASIGNADA, detalle, orden.etapa_actual)
    return orden


@transaction.atomic
def cambiar_prioridad(orden, usuario, prioritaria):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.ASIGNAR, orden)
    if orden.estado in Orden.CERRADAS:
        raise ValidationError("Una orden terminada o anulada no cambia de prioridad.")
    if orden.prioritaria != prioritaria:
        orden.prioritaria = prioritaria
        orden.save()
        cambio = "No → Sí" if prioritaria else "Sí → No"
        registrar(orden, usuario, Accion.PRIORIDAD, {"Prioritaria": cambio}, orden.etapa_actual)
    return orden


@transaction.atomic
def avanzar(orden, usuario, etapa_vista_id):
    permisos.exigir(usuario, permisos.AVANZAR)
    orden = bloquear(orden)
    if orden.estado != Estado.EN_PRODUCCION or str(orden.etapa_actual_id) != str(etapa_vista_id):
        raise ValidationError("Esta etapa ya se registró o la orden cambió. Revise su estado actual.")
    permisos.exigir(usuario, permisos.AVANZAR, orden)
    if orden.detenida:
        raise ValidationError("La orden está detenida. La líder de producción debe reanudarla.")
    if usuario.rol == Rol.OPERARIO and orden.asignado_a_id != usuario.pk:
        raise ValidationError("Esta etapa no está asignada a usted. Pida a la líder que se la asigne.")
    origen = orden.etapa_actual
    destino = origen.siguiente()
    antes = orden.asignado_a
    orden.etapa_actual = destino
    orden.motivo_cambio = ""
    nota = ""
    if not sigue_en_la_orden(antes, destino):
        orden.asignado_a = unico_operario(destino)
        if orden.asignado_a:
            nota = UNICA_PERSONA
    if destino is None:
        orden.estado = Estado.TERMINADA
    orden.save()
    detalle = {"Asignada a": f"{como_texto(antes)} → {como_texto(orden.asignado_a)}{nota}"}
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
def mantener_asignacion(orden, usuario):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.ASIGNAR, orden)
    if not orden.motivo_cambio:
        raise ValidationError("No hay un pedido de cambio de operario pendiente.")
    detalle = {"Motivo del pedido": orden.motivo_cambio, "Sigue a cargo": str(orden.asignado_a)}
    orden.motivo_cambio = ""
    orden.save()
    registrar(orden, usuario, Accion.CAMBIO_RECHAZADO, detalle, orden.etapa_actual)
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


def destino_al_devolver(orden):
    if orden.estado == Estado.TERMINADA:
        return orden.tipo.etapas.last()
    return orden.etapa_actual.anterior()


@transaction.atomic
def devolver(orden, usuario, motivo):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.DEVOLVER, orden)
    if orden.estado not in (Estado.EN_PRODUCCION, Estado.TERMINADA):
        raise ValidationError("Solo se devuelven órdenes en producción o terminadas.")
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValidationError("Escriba por qué devuelve la orden.")
    origen = orden.etapa_actual
    destino = destino_al_devolver(orden)
    antes = orden.asignado_a
    if destino is None:
        orden.estado = Estado.ESPERANDO_DISENO
        orden.etapa_actual = None
        orden.asignado_a = None
        orden.motivo_detencion = ""
        orden.disenos.filter(estado=VersionDiseno.Estado.ACEPTADA).update(estado=VersionDiseno.Estado.ESPERANDO)
    else:
        orden.estado = Estado.EN_PRODUCCION
        orden.etapa_actual = destino
        orden.asignado_a = unico_operario(destino)
    orden.motivo_cambio = ""
    orden.save()
    detalle = {"Motivo": motivo, "Asignada a": f"{como_texto(antes)} → {como_texto(orden.asignado_a)}"}
    registrar(orden, usuario, Accion.DEVUELTA, detalle, origen, destino)
    return orden


@transaction.atomic
def anular(orden, usuario, motivo):
    orden = bloquear(orden)
    permisos.exigir(usuario, permisos.ANULAR, orden)
    if orden.estado in Orden.CERRADAS:
        raise ValidationError("La orden ya está terminada o anulada.")
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValidationError("Escriba por qué se anula la orden.")
    antes = orden.get_estado_display()
    origen = orden.etapa_actual
    orden.estado = Estado.ANULADA
    orden.etapa_actual = None
    orden.asignado_a = None
    orden.motivo_detencion = ""
    orden.motivo_cambio = ""
    orden.motivo_anulacion = motivo
    orden.save()
    registrar(orden, usuario, Accion.ANULADA, {"Estado": f"{antes} → Anulada", "Motivo": motivo}, origen)
    return orden


@transaction.atomic
def liberar_asignaciones(usuario):
    puede_seguir = Q(
        asignado_a__is_active=True, asignado_a__rol=Rol.OPERARIO, asignado_a__area_id=F("etapa_actual__area_id"),
    )
    atascadas = Orden.objects.select_for_update(of=("self",)).filter(
        estado=Estado.EN_PRODUCCION, asignado_a__isnull=False,
    ).exclude(puede_seguir)
    for orden in atascadas:
        antes = orden.asignado_a
        orden.asignado_a = unico_operario(orden.etapa_actual)
        orden.motivo_cambio = ""
        orden.save()
        detalle = {
            "Asignada a": f"{antes} → {como_texto(orden.asignado_a)}",
            "Motivo": f"{antes} ya no puede avanzar esta etapa",
        }
        registrar(orden, usuario, Accion.ASIGNADA, detalle, orden.etapa_actual)
