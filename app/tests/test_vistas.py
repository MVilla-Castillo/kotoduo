"""Pruebas HTTP: autenticación, formularios, 403 y escape de salida."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from produccion.forms import OrdenForm
from produccion.models import Evento, Orden

from .conftest import CLAVE


@pytest.mark.parametrize("usuario,destino", [
    ("op_prod", "mi_area"), ("diseno", "mi_area"), ("lider", "tablero"),
    ("ventas", "tablero"), ("admin", "tablero"),
])
def test_cp01_login_redirige_segun_rol(client, usuarios, usuario, destino):
    r = client.post(reverse("login"), {"username": usuario, "password": CLAVE}, follow=True)
    assert r.redirect_chain[-1][0] == reverse(destino)


def test_cp02_login_fallido_mensaje_generico_y_log(client, usuarios, caplog):
    with caplog.at_level("WARNING", logger="seguridad"):
        r = client.post(reverse("login"), {"username": "op_prod", "password": "incorrecta"})
    assert "Usuario o contraseña incorrectos" in r.content.decode()
    assert "LOGIN_FALLIDO usuario=op_prod" in caplog.text
    assert "incorrecta" not in caplog.text


def test_cp03_anonimo_es_redirigido_al_login(client, db):
    for nombre in ("tablero", "mi_area", "orden_nueva"):
        r = client.get(reverse(nombre))
        assert r.status_code == 302 and reverse("login") in r.url


def test_cp04_contrasena_guardada_con_argon2(usuarios):
    assert usuarios["ventas"].password.startswith("argon2$argon2id$")


def _post_orden(client, tipo, **cambios):
    datos = {"tipo": tipo.pk, "producto": "Polera", "cantidad": 10, "tecnica": "Bordado",
             "materiales": "", "fecha_entrega": (timezone.localdate() + timedelta(days=3)).isoformat(),
             "ficha_texto": "Tallas: M 10"}
    datos.update(cambios)
    return client.post(reverse("orden_nueva"), datos)


def test_cp05_ventas_registra_orden_por_formulario(client, usuarios, tipo):
    client.force_login(usuarios["ventas"])
    r = _post_orden(client, tipo)
    o = Orden.objects.get()
    assert r.status_code == 302 and r.url == o.get_absolute_url()
    assert o.ficha == {"Tallas": "M 10"} and o.creada_por == usuarios["ventas"]


@pytest.mark.parametrize("cambio", [{"producto": ""}, {"cantidad": 0}, {"fecha_entrega": "2000-01-01"}])
def test_cp06_campos_obligatorios_y_rangos(client, usuarios, tipo, cambio):
    client.force_login(usuarios["ventas"])
    r = _post_orden(client, tipo, **cambio)
    assert r.status_code == 200 and 'class="error"' in r.content.decode()
    assert not Orden.objects.exists()


def test_cp07_formulario_sin_precios_ni_contactos():
    campos = " ".join(OrdenForm().fields).lower()
    for prohibido in ("precio", "monto", "valor", "telefono", "email", "correo", "contacto", "rut"):
        assert prohibido not in campos


@pytest.mark.parametrize("ficha", ["sin separador", "\n".join(f"d{i}: v" for i in range(21)), "a: 1\na: 2"])
def test_cp08_ficha_invalida_se_rechaza(client, usuarios, tipo, ficha):
    client.force_login(usuarios["ventas"])
    r = _post_orden(client, tipo, ficha_texto=ficha)
    assert r.status_code == 200 and not Orden.objects.exists()


def test_cp09_xss_e_inyeccion_se_guardan_como_texto(client, usuarios, tipo):
    client.force_login(usuarios["ventas"])
    payload = "<script>alert(1)</script>' OR 1=1 --"
    _post_orden(client, tipo, producto=payload, ficha_texto=f"Nota: {payload}")
    o = Orden.objects.get()
    assert o.producto == payload
    html = client.get(o.get_absolute_url()).content.decode()
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_cp10_operario_no_puede_crear_orden(client, usuarios, tipo):
    client.force_login(usuarios["op_prod"])
    assert client.get(reverse("orden_nueva")).status_code == 403
    assert _post_orden(client, tipo).status_code == 403
    assert not Orden.objects.exists()


def test_cp12_lider_post_directo_a_respuesta_del_cliente_da_403(client, usuarios, orden):
    client.force_login(usuarios["lider"])
    r = client.post(reverse("diseno_cliente", args=[orden.codigo]), {"decision": "aprobar"})
    assert r.status_code == 403
    orden.refresh_from_db()
    assert orden.estado == Orden.Estado.PENDIENTE_LIBERACION


def test_cp13_operario_termina_etapa_asignada_desde_mi_area(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["op_prod"])
    html = client.get(reverse("mi_area")).content.decode()
    assert orden_en_proceso.codigo in html and "Tomar" not in html
    assert "Terminar etapa" in html and "Embalaje (Producción)" in html  # muestra qué sigue
    r = client.post(reverse("orden_avanzar", args=[orden_en_proceso.codigo]),
                    {"etapa_esperada": orden_en_proceso.etapa_actual_id, "next": reverse("mi_area")})
    assert r.status_code == 302 and r.url == reverse("mi_area")
    orden_en_proceso.refresh_from_db()
    assert orden_en_proceso.etapa_actual.nombre == "Embalaje"
    html = client.get(reverse("mi_area")).content.decode()
    assert "No tienes trabajos asignados" in html  # Embalaje espera que la líder lo asigne


def test_cp15_operario_de_otra_area_post_directo_da_403(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["op_subli"])
    antes = Evento.objects.count()
    r = client.post(reverse("orden_avanzar", args=[orden_en_proceso.codigo]),
                    {"etapa_esperada": orden_en_proceso.etapa_actual_id})
    assert r.status_code == 403
    orden_en_proceso.refresh_from_db()
    assert orden_en_proceso.etapa_actual.nombre == "Costura" and Evento.objects.count() == antes


def test_cp16_doble_envio_muestra_aviso(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["op_prod"])
    url = reverse("orden_avanzar", args=[orden_en_proceso.codigo])
    datos = {"etapa_esperada": orden_en_proceso.etapa_actual_id}
    client.post(url, datos)
    r = client.post(url, datos, follow=True)
    assert "ya fue avanzada" in r.content.decode()


def test_cp17_roles_sin_permiso_reciben_403(client, usuarios, orden):
    """Cada rol solo hace lo suyo: un POST forzado a una acción ajena da 403."""
    ajenas = {
        "diseno": ("orden_avanzar", "orden_asignar", "orden_reanudar", "diseno_cliente"),
        "ventas": ("orden_avanzar", "orden_asignar", "orden_reanudar", "diseno_subir"),
        "op_prod": ("orden_asignar", "orden_reanudar", "diseno_subir", "diseno_cliente"),
    }
    for usuario, acciones in ajenas.items():
        client.force_login(usuarios[usuario])
        assert client.get(reverse("tablero")).status_code == 200
        for nombre in acciones:
            assert client.post(reverse(nombre, args=[orden.codigo]), {"etapa_esperada": 1}).status_code == 403, (usuario, nombre)
    client.force_login(usuarios["diseno"])
    assert client.post(reverse("orden_nueva"), {}).status_code == 403


def test_acciones_solo_por_post(client, usuarios, orden):
    client.force_login(usuarios["lider"])
    assert client.get(reverse("orden_asignar", args=[orden.codigo])).status_code == 405


def test_historial_visible_solo_para_administracion(client, usuarios, orden):
    client.force_login(usuarios["lider"])
    assert "Historial" not in client.get(orden.get_absolute_url()).content.decode()
    client.force_login(usuarios["admin"])
    assert "Historial" in client.get(orden.get_absolute_url()).content.decode()


def test_tablero_parcial_muestra_columnas_y_siguiente(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["lider"])
    html = client.get(reverse("tablero_parcial")).content.decode()
    assert "Producción" in html and orden_en_proceso.codigo in html and "Sigue: Embalaje (Producción)" in html


def test_cp32_cabeceras_de_seguridad(client, usuarios):
    client.force_login(usuarios["lider"])
    r = client.get(reverse("tablero"))
    assert r["X-Frame-Options"] == "DENY" and r["X-Content-Type-Options"] == "nosniff"


def test_parcial_htmx_con_sesion_expirada_redirige_al_login(client, db):
    for nombre in ("tablero_parcial", "mi_area_siguiente"):
        r = client.get(reverse(nombre))
        assert r.status_code == 204 and r["HX-Redirect"] == reverse("login")


def test_cp32_post_sin_token_csrf_es_rechazado(usuarios, orden):
    from django.test import Client

    c = Client(enforce_csrf_checks=True)
    c.force_login(usuarios["lider"])
    assert c.post(reverse("orden_asignar", args=[orden.codigo])).status_code == 403
    orden.refresh_from_db()
    assert orden.asignado_a is None


def test_cp32_cookie_de_sesion_segura(client, usuarios, settings):
    r = client.post(reverse("login"), {"username": "lider", "password": CLAVE})
    cookie = r.cookies[settings.SESSION_COOKIE_NAME]
    assert cookie["httponly"] and cookie["samesite"] == "Lax"
    assert settings.SESSION_COOKIE_AGE == 8 * 60 * 60
