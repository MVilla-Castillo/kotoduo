import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse

from cuentas.models import Rol, Usuario
from produccion import services
from produccion.models import Evento, Orden, VersionDiseno

from .conftest import CLAVE
from .test_administracion import datos_usuario
from .test_vistas import entrar


def test_boton_terminar_muestra_codigo_y_producto(client, usuarios, orden_en_costura):
    html = entrar(client, usuarios["op_prod"]).get(reverse("mi_area")).content.decode()
    assert f"Confirmar: terminé Costura de {orden_en_costura.codigo} · Polerón colegio × 50" in html


def test_cambio_de_la_ficha_avisa_al_operario(client, usuarios, orden_en_costura):
    entrar(client, usuarios["op_prod"])
    firma = client.get(reverse("mi_area")).context["firma"]
    services.editar_orden(orden_en_costura, usuarios["ventas"], {"tipo": orden_en_costura.tipo, "cantidad": 80})
    url = reverse("mi_area") + f"?actual={firma}"
    assert client.get(url, HTTP_HX_REQUEST="true").context["cambio"]


def test_lider_devuelve_una_etapa_con_motivo(usuarios, orden_en_costura):
    with pytest.raises(ValidationError):
        services.devolver(orden_en_costura, usuarios["lider"], "  ")
    orden = services.devolver(orden_en_costura, usuarios["lider"], "Costura mal registrada")
    assert orden.etapa_actual.nombre == "Sublimado" and orden.asignado_a == usuarios["op_subli"]
    evento = orden.eventos.last()
    assert evento.accion == Evento.Accion.DEVUELTA and evento.detalle["Motivo"] == "Costura mal registrada"


def test_orden_terminada_por_error_vuelve_a_su_ultima_etapa(usuarios, orden_en_costura):
    orden = services.avanzar(orden_en_costura, usuarios["op_prod"], orden_en_costura.etapa_actual_id)
    orden = services.avanzar(orden, usuarios["op_prod"], orden.etapa_actual_id)
    assert orden.estado == Orden.Estado.TERMINADA
    orden = services.devolver(orden, usuarios["lider"], "Faltaba embalar 10")
    assert orden.estado == Orden.Estado.EN_PRODUCCION and orden.etapa_actual.nombre == "Embalaje"


def test_aceptacion_por_error_vuelve_a_esperar_al_cliente(usuarios, orden_en_produccion):
    orden = services.devolver(orden_en_produccion, usuarios["admin"], "El cliente no había respondido")
    assert orden.estado == Orden.Estado.ESPERANDO_DISENO and orden.etapa_actual is None
    assert orden.diseno_actual.estado == VersionDiseno.Estado.ESPERANDO
    services.respuesta_cliente(orden, usuarios["ventas"], False, "Cambiar el color")


def test_solo_lider_y_administracion_devuelven(client, usuarios, orden_en_costura):
    for nombre in ("ventas", "op_prod", "diseno"):
        with pytest.raises(PermissionDenied):
            services.devolver(orden_en_costura, usuarios[nombre], "No me corresponde")
    html = entrar(client, usuarios["lider"]).get(orden_en_costura.get_absolute_url()).content.decode()
    assert "Devolver a Sublimado (Sublimación)" in html
    html = entrar(client, usuarios["op_prod"]).get(orden_en_costura.get_absolute_url()).content.decode()
    assert "Devolver a" not in html


def test_desactivar_operario_libera_sus_ordenes(client, usuarios, orden_en_costura):
    operario = usuarios["op_prod"]
    datos = datos_usuario(username="op_prod", first_name="", last_name="", area=operario.area_id, clave="")
    del datos["is_active"]
    entrar(client, usuarios["admin"]).post(reverse("usuario_editar", args=[operario.pk]), datos)
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.asignado_a == usuarios["op_prod2"]
    assert orden_en_costura.eventos.last().detalle["Motivo"] == "op_prod ya no puede avanzar esta etapa"


def test_cambiar_el_area_del_operario_libera_sus_ordenes(client, usuarios, areas, orden_en_costura):
    operario = usuarios["op_prod"]
    datos = datos_usuario(username="op_prod", area=areas["Sublimación"].pk, clave="")
    entrar(client, usuarios["admin"]).post(reverse("usuario_editar", args=[operario.pk]), datos)
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.asignado_a == usuarios["op_prod2"]


def test_cambiar_el_area_de_la_etapa_libera_la_orden(usuarios, areas, orden_en_costura):
    etapa = orden_en_costura.etapa_actual
    etapa.area = areas["Sublimación"]
    etapa.save()
    services.liberar_asignaciones(usuarios["admin"])
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.asignado_a == usuarios["op_subli"]


def test_operario_no_detiene_ordenes_de_otra_area(usuarios, orden_en_costura):
    with pytest.raises(PermissionDenied):
        services.detener(orden_en_costura, usuarios["op_subli"], "No es de mi área")


def test_terminar_con_sesion_vencida_vuelve_a_la_orden(client, usuarios, orden_en_costura):
    antes = Evento.objects.count()
    url = reverse("orden_avanzar", args=[orden_en_costura.codigo])
    respuesta = client.post(url, {"etapa": orden_en_costura.etapa_actual_id})
    assert respuesta.url.startswith(reverse("login"))
    respuesta = client.post(respuesta.url, {"username": "op_prod", "password": CLAVE}, follow=True)
    assert respuesta.redirect_chain[-1][0] == orden_en_costura.get_absolute_url()
    assert "La acción no se registró" in respuesta.content.decode()
    assert Evento.objects.count() == antes


def test_pagina_trae_el_aviso_de_sin_conexion_oculto(client, usuarios):
    html = entrar(client, usuarios["op_prod"]).get(reverse("mi_area")).content.decode()
    assert '<p id="sin-conexion" class="aviso" role="alert" hidden>' in html


@pytest.mark.parametrize("nombre", ["admin", "ventas"])
def test_administracion_y_ventas_reanudan(usuarios, orden_en_costura, nombre):
    services.detener(orden_en_costura, usuarios["op_prod"], "Falta hilo")
    assert not services.reanudar(orden_en_costura, usuarios[nombre]).detenida


def test_anular_exige_motivo_y_cierra_la_orden(usuarios, orden_en_costura):
    with pytest.raises(ValidationError):
        services.anular(orden_en_costura, usuarios["ventas"], "")
    orden = services.anular(orden_en_costura, usuarios["ventas"], "El cliente canceló")
    assert orden.estado == Orden.Estado.ANULADA and orden.etapa_actual is None and orden.asignado_a is None
    assert orden.siguiente_paso == "Orden anulada." and not orden.atrasada
    with pytest.raises(ValidationError):
        services.avanzar(orden, usuarios["lider"], None)
    with pytest.raises(ValidationError):
        services.editar_orden(orden, usuarios["ventas"], {"tipo": orden.tipo, "cantidad": 5})
    with pytest.raises(ValidationError):
        services.anular(orden, usuarios["lider"], "Otra vez")


def test_ventas_anula_solo_sus_ordenes(usuarios, orden):
    otra_venta = Usuario.objects.create_user("ventas2", password="x-Clave-123", rol=Rol.VENTAS)
    with pytest.raises(PermissionDenied):
        services.anular(orden, otra_venta, "No es mía")


def test_orden_anulada_sale_del_tablero_y_de_diseno(client, usuarios, orden):
    services.anular(orden, usuarios["ventas"], "El cliente canceló")
    assert orden.codigo not in entrar(client, usuarios["lider"]).get(reverse("tablero")).content.decode()
    html = entrar(client, usuarios["diseno"]).get(reverse("mi_area")).content.decode()
    assert orden.codigo not in html
    html = client.get(orden.get_absolute_url()).content.decode()
    assert "El cliente canceló" in html and "Anular orden" not in html


def test_doble_toque_en_asignar_no_duplica_el_evento(usuarios, orden_en_costura):
    antes = orden_en_costura.eventos.count()
    services.asignar(orden_en_costura, usuarios["lider"], usuarios["op_prod"].pk)
    assert orden_en_costura.eventos.count() == antes
