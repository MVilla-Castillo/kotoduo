import pytest
from django.core.exceptions import ValidationError

from cuentas import permisos
from cuentas.models import Rol, Usuario

ROLES = [Rol.ADMIN, Rol.LIDER, Rol.VENTAS, Rol.DISENO, Rol.OPERARIO]
ESPERADO = {
    permisos.CREAR_ORDEN: [1, 1, 1, 0, 0],
    permisos.EDITAR_ORDEN: [1, 1, 1, 0, 0],
    permisos.SUBIR_DISENO: [1, 0, 0, 1, 0],
    permisos.ACEPTAR_DISENO: [1, 0, 1, 0, 0],
    permisos.ASIGNAR: [1, 1, 0, 0, 0],
    permisos.AVANZAR: [1, 1, 0, 0, 1],
    permisos.DETENER: [1, 1, 1, 1, 1],
    permisos.REANUDAR: [1, 1, 1, 0, 0],
    permisos.PEDIR_CAMBIO: [0, 0, 0, 0, 1],
    permisos.DEVOLVER: [1, 1, 0, 0, 0],
    permisos.ANULAR: [1, 1, 1, 0, 0],
    permisos.ADMINISTRAR: [1, 0, 0, 0, 0],
}


@pytest.mark.parametrize("accion", ESPERADO)
@pytest.mark.parametrize("indice", range(len(ROLES)))
def test_matriz_rol_por_accion(db, accion, indice):
    usuario = Usuario(username="x", rol=ROLES[indice])
    assert permisos.puede(usuario, accion) == bool(ESPERADO[accion][indice])


def test_accion_desconocida_se_niega(db):
    assert not permisos.puede(Usuario(rol=Rol.ADMIN), "borrar_todo")


def test_usuario_inactivo_no_puede_nada(db):
    usuario = Usuario(rol=Rol.ADMIN, is_active=False)
    assert not any(permisos.puede(usuario, accion) for accion in ESPERADO)


def test_operario_solo_avanza_en_su_area(orden_en_costura, usuarios):
    assert permisos.puede(usuarios["op_prod"], permisos.AVANZAR, orden_en_costura)
    assert not permisos.puede(usuarios["op_subli"], permisos.AVANZAR, orden_en_costura)
    assert permisos.puede(usuarios["lider"], permisos.AVANZAR, orden_en_costura)


def test_ventas_edita_solo_sus_ordenes(orden, usuarios):
    otra_venta = Usuario.objects.create_user("ventas2", password="x-Clave-123", rol=Rol.VENTAS)
    assert permisos.puede(usuarios["ventas"], permisos.EDITAR_ORDEN, orden)
    assert not permisos.puede(otra_venta, permisos.EDITAR_ORDEN, orden)


def test_operario_debe_tener_area(usuarios):
    with pytest.raises(ValidationError, match="debe tener un área"):
        Usuario(username="nuevo", rol=Rol.OPERARIO).clean()
    usuarios["op_prod"].clean()
