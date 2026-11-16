"""Matriz de permisos: fuente única de autorización (SEG-01).

Refleja la matriz del Informe 1 (§10.1.1) con los cambios C3–C5 y el flujo que
confirmó Kotoduo (R-05): Ventas registra el OK del cliente y la líder asigna.
Toda acción de escritura se verifica en el servidor con `exigir()`, aunque la
interfaz oculte el botón. Una acción no listada se deniega por defecto.
"""
from functools import wraps

from django.core.exceptions import PermissionDenied

from .models import ROLES_CON_AREA, Rol

VER_TABLERO = "ver_tablero"
CREAR_ORDEN = "crear_orden"
EDITAR_ORDEN = "editar_orden"  # Sprint 2
ASIGNAR = "asignar"  # asignar la etapa actual a un operario y marcar prioridad (R-05)
SUBIR_DISENO = "subir_diseno"
ACEPTAR_DISENO = "aceptar_diseno"  # Ventas registra la respuesta del cliente (C5, R-05)
DETENER = "detener"  # supuesto S2
REANUDAR = "reanudar"  # supuesto S3
AVANZAR = "avanzar"  # terminar la etapa asignada
ADMINISTRAR = "administrar"  # usuarios, configuración e historial

A, L, V, D, O = Rol.ADMIN, Rol.LIDER, Rol.VENTAS, Rol.DISENO, Rol.OPERARIO

MATRIZ = {
    VER_TABLERO: {A, L, V, D, O},
    CREAR_ORDEN: {A, L, V},
    EDITAR_ORDEN: {A, L, V},  # Ventas: solo propias
    ASIGNAR: {A, L},
    SUBIR_DISENO: {A, D},
    ACEPTAR_DISENO: {A, V},  # si el cliente acepta, el sistema ingresa la orden a producción
    DETENER: {A, L, V, D, O},
    REANUDAR: {L},  # solo la líder destraba lo detenido (S3)
    AVANZAR: {A, L, O},  # Operario: solo su área y lo que tiene asignado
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
