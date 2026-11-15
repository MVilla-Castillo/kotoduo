"""Ajustes de la revisión de diseño: tablero que conserva el desplazamiento, bandeja e historial legible."""
from django.urls import reverse

from produccion import services

from .conftest import archivo_png


def test_refresco_reemplaza_solo_columnas_y_avisos(client, usuarios, orden_en_bordado):
    client.force_login(usuarios["coord"])
    pagina = client.get(reverse("tablero")).content.decode()
    assert 'id="tablero" class="kanban"' in pagina  # el contenedor con desplazamiento no se recrea
    parcial = client.get(reverse("tablero_parcial")).content.decode()
    assert 'class="kanban"' not in parcial
    assert 'id="avisos" hx-swap-oob="true"' in parcial


def test_bandeja_muestra_lo_que_espera_a_cada_rol(client, usuarios, orden):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    client.force_login(usuarios["coord"])
    assert "Validar el diseño" in client.get(reverse("tablero")).content.decode()
    client.force_login(usuarios["ventas"])
    assert "Esperan tu respuesta" not in client.get(reverse("tablero")).content.decode()

    services.validar_diseno(orden, usuarios["coord"], True)
    assert "Registrar la respuesta del cliente" in client.get(reverse("tablero")).content.decode()
    services.respuesta_cliente(orden, usuarios["ventas"], True)
    client.force_login(usuarios["coord"])
    assert "Liberar a producción" in client.get(reverse("tablero")).content.decode()
    client.force_login(usuarios["op_bordado"])
    assert "Esperan tu respuesta" not in client.get(reverse("tablero")).content.decode()


def test_historial_en_palabras(client, usuarios, orden_en_bordado):
    client.force_login(usuarios["admin"])
    html = client.get(orden_en_bordado.get_absolute_url()).content.decode()
    assert "Estado: Pendiente de liberación → En producción" in html
    assert "Versión: 1" in html
    assert "pendiente_liberacion" not in html


def test_cp24_csp_y_cookie_csrf_httponly(client, db):
    r = client.get(reverse("login"))
    assert "default-src 'self'" in r["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in r["Content-Security-Policy"]
    assert r.cookies["csrftoken"]["httponly"]


def test_seg10_pagina_404_generica_en_espanol(client, usuarios):
    client.force_login(usuarios["coord"])
    r = client.get("/no-existe/")
    assert r.status_code == 404
    assert "No encontramos esa página" in r.content.decode()
