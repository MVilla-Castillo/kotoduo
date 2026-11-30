"""Matriz de permisos: fuente única de autorización (SEG-01).

Refleja la matriz del Informe 1 (§10.1.1) con los cambios C3–C5 del Informe 2.
Toda acción de escritura se verifica en el servidor con `exigir()`, aunque la
interfaz oculte el botón. Una acción no listada se deniega por defecto.
"""
from functools import wraps

from django.core.exceptions import PermissionDenied

from .models import ROLES_CON_AREA, Rol

VER_TABLERO = "ver_tablero"
VER_DISENO = "ver_diseno"  # descarga del archivo de diseño (SEG-12)
CREAR_ORDEN = "crear_orden"
EDITAR_ORDEN = "editar_orden"  # Sprint 2
LIBERAR = "liberar"
PRIORIZAR = "priorizar"  # Sprint 2: priorizar y reasignar
SUBIR_DISENO = "subir_diseno"  # Sprint 2
VALIDAR_DISENO = "validar_diseno"  # Sprint 2 (supuesto S1)
ACEPTAR_DISENO = "aceptar_diseno"  # Sprint 2 (cambio C5)
DETENER = "detener"  # Sprint 2 (supuesto S2)
REANUDAR = "reanudar"  # Sprint 2 (supuesto S3)
AVANZAR = "avanzar"  # tomar y terminar etapa
ADMINISTRAR = "administrar"  # usuarios, configuración e historial

A, C, V, D, O, P = Rol.ADMIN, Rol.COORDINACION, Rol.VENTAS, Rol.DISENO, Rol.OPERARIO, Rol.PANTALLA

MATRIZ = {
    VER_TABLERO: {A, C, V, D, O, P},
    VER_DISENO: {A, C, V, D, O},  # Pantalla no descarga archivos de clientes
    CREAR_ORDEN: {A, C, V},
    EDITAR_ORDEN: {A, C, V},  # Ventas: solo propias
    LIBERAR: {A, C},
    PRIORIZAR: {A, C},
    SUBIR_DISENO: {A, C, D},
    VALIDAR_DISENO: {A, C},
    ACEPTAR_DISENO: {A, C, V},
    DETENER: {A, C, V, D, O},
    REANUDAR: {A, C},
    AVANZAR: {A, C, D, O},  # Diseño y Operario: solo su área
    ADMINISTRAR: {A},
}


def puede(usuario, accion, orden=None):
    """True si el usuario puede ejecutar la acción (sobre la orden, si se indica)."""
    if not getattr(usuario, "is_authenticated", False) or not usuario.is_active:
        return False
    if usuario.rol not in MATRIZ.get(accion, set()):
        return False
    if orden is None:
        return True
    if accion == EDITAR_ORDEN and usuario.rol == Rol.VENTAS:
        return orden.creada_por_id == usuario.pk
    if accion == AVANZAR and usuario.rol in ROLES_CON_AREA:
        return orden.etapa_actual_id is not None and orden.etapa_actual.area_id == usuario.area_id
    if accion == VER_DISENO and usuario.rol == Rol.OPERARIO:
        # El operario solo ve el diseño de la orden que está en su propia área.
        return (
            orden.estado == "en_produccion"
            and orden.etapa_actual_id is not None
            and orden.etapa_actual.area_id == usuario.area_id
        )
    return True


def exigir(usuario, accion, orden=None):
    if not puede(usuario, accion, orden):
        raise PermissionDenied("No tiene permiso para esta acción.")


def requiere_permiso(accion):
    """Decorador de vistas: 403 si el rol no tiene la acción en la matriz."""

    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            exigir(request.user, accion)
            return vista(request, *args, **kwargs)

        return envoltura

    return decorador
