"""Descarga de diseños con autorización por objeto (SEG-12).

Tener sesión no basta: el archivo de una orden solo lo ve quien participa en
ella. Esto evita que un `pk` secuencial permita descargar diseños ajenos.
"""
import pytest
from django.urls import reverse


def _url(version):
    return reverse("diseno_archivo", args=[version.pk])


@pytest.mark.parametrize("usuario", ["admin", "coord", "ventas", "diseno", "op_bordado"])
def test_roles_autorizados_descargan_el_diseno(client, usuarios, orden_en_bordado, usuario):
    version = orden_en_bordado.disenos.get()
    client.force_login(usuarios[usuario])
    r = client.get(_url(version))
    assert r.status_code == 200
    assert r["Content-Type"] == "image/png"


@pytest.mark.parametrize("usuario", ["op_terminacion", "pantalla"])
def test_roles_no_autorizados_no_descargan_el_diseno(client, usuarios, orden_en_bordado, usuario):
    version = orden_en_bordado.disenos.get()
    client.force_login(usuarios[usuario])
    assert client.get(_url(version)).status_code == 403


def test_operario_no_ve_diseno_de_orden_aun_no_liberada(client, usuarios, orden_con_diseno):
    version = orden_con_diseno.disenos.get()
    client.force_login(usuarios["op_bordado"])
    assert client.get(_url(version)).status_code == 403


def test_ficha_del_area_actual_muestra_el_diseno(client, usuarios, orden_en_bordado):
    version = orden_en_bordado.disenos.get()
    client.force_login(usuarios["op_bordado"])
    html = client.get(reverse("mi_area")).content.decode()
    assert _url(version) in html


@pytest.mark.parametrize("usuario", ["op_terminacion", "pantalla"])
def test_detalle_oculta_enlace_y_vista_previa_sin_autorizacion(client, usuarios, orden_en_bordado, usuario):
    version = orden_en_bordado.disenos.get()
    client.force_login(usuarios[usuario])
    html = client.get(orden_en_bordado.get_absolute_url()).content.decode()
    assert _url(version) not in html
    assert "El archivo del diseño está disponible para las áreas que trabajan la orden." in html


def test_detalle_muestra_enlace_a_quien_puede_verlo(client, usuarios, orden_en_bordado):
    version = orden_en_bordado.disenos.get()
    client.force_login(usuarios["ventas"])
    html = client.get(orden_en_bordado.get_absolute_url()).content.decode()
    assert _url(version) in html
