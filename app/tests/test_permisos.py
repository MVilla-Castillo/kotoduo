"""Matriz de permisos (SEG-01): cada rol contra cada acción de la matriz del informe §4.5.3."""
import pytest

from cuentas import permisos as p
from cuentas.models import Rol
from produccion import services

SI = True
NO = False
# Acción: (admin, coordinación, ventas, diseño, operario, pantalla)
ESPERADO = {
    p.VER_TABLERO: (SI, SI, SI, SI, SI, SI),
    p.VER_DISENO: (SI, SI, SI, SI, SI, NO),
    p.CREAR_ORDEN: (SI, SI, SI, NO, NO, NO),
    p.EDITAR_ORDEN: (SI, SI, SI, NO, NO, NO),
    p.LIBERAR: (SI, SI, NO, NO, NO, NO),
    p.PRIORIZAR: (SI, SI, NO, NO, NO, NO),
    p.SUBIR_DISENO: (SI, SI, NO, SI, NO, NO),
    p.VALIDAR_DISENO: (SI, SI, NO, NO, NO, NO),
    p.ACEPTAR_DISENO: (SI, SI, SI, NO, NO, NO),
    p.DETENER: (SI, SI, SI, SI, SI, NO),
    p.REANUDAR: (SI, SI, NO, NO, NO, NO),
    p.AVANZAR: (SI, SI, NO, SI, SI, NO),
    p.ADMINISTRAR: (SI, NO, NO, NO, NO, NO),
}
ROLES = [Rol.ADMIN, Rol.COORDINACION, Rol.VENTAS, Rol.DISENO, Rol.OPERARIO, Rol.PANTALLA]


class _U:
    is_authenticated = True
    is_active = True
    pk = 1
    area_id = None

    def __init__(self, rol):
        self.rol = rol


@pytest.mark.parametrize("accion", list(ESPERADO))
@pytest.mark.parametrize("i", range(6))
def test_matriz_rol_por_accion(accion, i):
    assert p.puede(_U(ROLES[i]), accion) is ESPERADO[accion][i]


def test_accion_desconocida_se_deniega():
    assert p.puede(_U(Rol.ADMIN), "accion_inexistente") is False


def test_usuario_inactivo_no_puede_nada():
    u = _U(Rol.ADMIN)
    u.is_active = False
    assert not any(p.puede(u, a) for a in ESPERADO)


def test_operario_solo_avanza_en_su_area(orden_en_bordado, usuarios):  # C4
    assert p.puede(usuarios["op_bordado"], p.AVANZAR, orden_en_bordado)
    assert not p.puede(usuarios["op_terminacion"], p.AVANZAR, orden_en_bordado)
    assert not p.puede(usuarios["diseno"], p.AVANZAR, orden_en_bordado)
    assert p.puede(usuarios["coord"], p.AVANZAR, orden_en_bordado)


def test_operario_solo_ve_diseno_de_su_area(orden_en_bordado, usuarios, datos_orden, aceptar_diseno):
    assert p.puede(usuarios["op_bordado"], p.VER_DISENO, orden_en_bordado)
    assert not p.puede(usuarios["op_terminacion"], p.VER_DISENO, orden_en_bordado)
    # Otra orden con diseño aceptado que todavía no se libera: el operario no la ve.
    otra = aceptar_diseno(services.crear_orden(usuarios["ventas"], datos_orden))
    assert otra.pk != orden_en_bordado.pk
    assert not p.puede(usuarios["op_bordado"], p.VER_DISENO, otra)
    assert p.puede(usuarios["coord"], p.VER_DISENO, orden_en_bordado)


def test_ventas_edita_solo_ordenes_propias(orden, usuarios):
    from cuentas.models import Usuario

    otra_venta = Usuario.objects.create_user("ventas2", password="x-Clave-123", rol=Rol.VENTAS)
    assert p.puede(usuarios["ventas"], p.EDITAR_ORDEN, orden)
    assert not p.puede(otra_venta, p.EDITAR_ORDEN, orden)


def test_solo_admin_entra_al_panel_de_administracion(usuarios):
    assert usuarios["admin"].is_staff and usuarios["admin"].is_superuser
    assert not any(u.is_staff for k, u in usuarios.items() if k != "admin")
