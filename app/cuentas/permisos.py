from django.core.exceptions import PermissionDenied

from .models import Rol

CREAR_ORDEN = "crear_orden"
EDITAR_ORDEN = "editar_orden"
SUBIR_DISENO = "subir_diseno"
ACEPTAR_DISENO = "aceptar_diseno"
ASIGNAR = "asignar"
AVANZAR = "avanzar"
DETENER = "detener"
REANUDAR = "reanudar"
PEDIR_CAMBIO = "pedir_cambio"
DEVOLVER = "devolver"
ANULAR = "anular"
ADMINISTRAR = "administrar"

MATRIZ = {
    CREAR_ORDEN: {Rol.ADMIN, Rol.LIDER, Rol.VENTAS},
    EDITAR_ORDEN: {Rol.ADMIN, Rol.LIDER, Rol.VENTAS},
    SUBIR_DISENO: {Rol.ADMIN, Rol.DISENO},
    ACEPTAR_DISENO: {Rol.ADMIN, Rol.VENTAS},
    ASIGNAR: {Rol.ADMIN, Rol.LIDER},
    AVANZAR: {Rol.ADMIN, Rol.LIDER, Rol.OPERARIO},
    DETENER: {Rol.ADMIN, Rol.LIDER, Rol.VENTAS, Rol.DISENO, Rol.OPERARIO},
    REANUDAR: {Rol.ADMIN, Rol.LIDER, Rol.VENTAS},
    PEDIR_CAMBIO: {Rol.OPERARIO},
    DEVOLVER: {Rol.ADMIN, Rol.LIDER},
    ANULAR: {Rol.ADMIN, Rol.LIDER, Rol.VENTAS},
    ADMINISTRAR: {Rol.ADMIN},
}


def puede(usuario, accion, orden=None):
    if not usuario.is_authenticated or not usuario.is_active:
        return False
    if usuario.rol not in MATRIZ.get(accion, set()):
        return False
    if orden is None:
        return True
    if accion in (EDITAR_ORDEN, ANULAR) and usuario.rol == Rol.VENTAS:
        return orden.creada_por_id == usuario.pk
    if accion in (AVANZAR, DETENER) and usuario.rol == Rol.OPERARIO:
        return orden.etapa_actual is not None and orden.etapa_actual.area_id == usuario.area_id
    return True


def exigir(usuario, accion, orden=None):
    if not puede(usuario, accion, orden):
        raise PermissionDenied("No tiene permiso para esta acción.")
