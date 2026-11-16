"""Matriz de permisos (SEG-01): cada rol contra cada acción de la matriz del informe §4.5.3."""
import pytest

from cuentas import permisos as p
from cuentas.models import Rol

SI = True
NO = False
# Acción: (admin, líder de producción, ventas, diseño, operario)
ESPERADO = {
    p.VER_TABLERO: (SI, SI, SI, SI, SI),
    p.CREAR_ORDEN: (SI, SI, SI, NO, NO),
    p.EDITAR_ORDEN: (SI, SI, SI, NO, NO),
    p.ASIGNAR: (SI, SI, NO, NO, NO),
    p.SUBIR_DISENO: (SI, NO, NO, SI, NO),
    p.ACEPTAR_DISENO: (SI, NO, SI, NO, NO),
    p.DETENER: (SI, SI, SI, SI, SI),
    p.REANUDAR: (NO, SI, NO, NO, NO),  # solo la líder
    p.AVANZAR: (SI, SI, NO, NO, SI),
    p.ADMINISTRAR: (SI, NO, NO, NO, NO),
}
ROLES = [Rol.ADMIN, Rol.LIDER, Rol.VENTAS, Rol.DISENO, Rol.OPERARIO]


class _U:
    is_authenticated = True
    is_active = True
    pk = 1
    area_id = None

    def __init__(self, rol):
        self.rol = rol


@pytest.mark.parametrize("accion", list(ESPERADO))
@pytest.mark.parametrize("i", range(5))
def test_matriz_rol_por_accion(accion, i):
    assert p.puede(_U(ROLES[i]), accion) is ESPERADO[accion][i]


def test_accion_desconocida_se_deniega():
    assert p.puede(_U(Rol.ADMIN), "accion_inexistente") is False


def test_usuario_inactivo_no_puede_nada():
    u = _U(Rol.ADMIN)
    u.is_active = False
    assert not any(p.puede(u, a) for a in ESPERADO)


def test_operario_solo_avanza_en_su_area(orden_en_proceso, usuarios):  # C4
    assert p.puede(usuarios["op_prod"], p.AVANZAR, orden_en_proceso)  # Costura es de Producción
    assert not p.puede(usuarios["op_subli"], p.AVANZAR, orden_en_proceso)
    assert not p.puede(usuarios["diseno"], p.AVANZAR, orden_en_proceso)
    assert p.puede(usuarios["lider"], p.AVANZAR, orden_en_proceso)


def test_ventas_edita_solo_ordenes_propias(orden, usuarios):
    from cuentas.models import Usuario

    otra_venta = Usuario.objects.create_user("ventas2", password="x-Clave-123", rol=Rol.VENTAS)
    assert p.puede(usuarios["ventas"], p.EDITAR_ORDEN, orden)
    assert not p.puede(otra_venta, p.EDITAR_ORDEN, orden)


def test_solo_admin_entra_al_panel_de_administracion(usuarios):
    assert usuarios["admin"].is_staff and usuarios["admin"].is_superuser
    assert not any(u.is_staff for k, u in usuarios.items() if k != "admin")
