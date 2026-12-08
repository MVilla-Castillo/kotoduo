from datetime import timedelta

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Rol, Usuario
from produccion import services
from produccion.forms import OrdenForm
from produccion.models import Area, Evento, Orden, VersionDiseno

from .conftest import CLAVE, PNG, archivo_png


def entrar(client, usuario):
    client.force_login(usuario)
    return client


def enviar_orden(client, tipo, **cambios):
    datos = {
        "tipo": tipo.pk, "producto": "Polera", "cantidad": 10, "tecnica": "Bordado", "materiales": "",
        "fecha_entrega": (timezone.localdate() + timedelta(days=3)).isoformat(), "ficha_texto": "Tallas: M 10",
    }
    datos.update(cambios)
    return client.post(reverse("orden_nueva"), datos)


@pytest.mark.parametrize("usuario,destino", [
    ("op_prod", "mi_area"), ("diseno", "mi_area"), ("lider", "tablero"), ("ventas", "tablero"), ("admin", "tablero"),
])
def test_cp01_login_lleva_a_la_pantalla_del_rol(client, usuarios, usuario, destino):
    respuesta = client.post(reverse("login"), {"username": usuario, "password": CLAVE}, follow=True)
    assert respuesta.redirect_chain[-1][0] == reverse(destino)


def test_cp02_login_fallido_con_mensaje_generico_y_registro(client, usuarios, caplog):
    with caplog.at_level("WARNING", logger="seguridad"):
        respuesta = client.post(reverse("login"), {"username": "op_prod", "password": "incorrecta"})
    assert "Usuario o contraseña incorrectos" in respuesta.content.decode()
    assert "LOGIN_FALLIDO usuario=op_prod" in caplog.text and "incorrecta" not in caplog.text


def test_cp03_sin_sesion_va_al_login(client, db):
    for nombre in ("tablero", "mi_area", "orden_nueva"):
        respuesta = client.get(reverse(nombre))
        assert respuesta.status_code == 302 and reverse("login") in respuesta.url


def test_cp03_refresco_htmx_sin_sesion_redirige_la_pagina(client, db):
    respuesta = client.get(reverse("tablero"), HTTP_HX_REQUEST="true")
    assert respuesta["HX-Redirect"] == reverse("login")


def test_cp04_contrasena_guardada_con_argon2id(usuarios):
    assert usuarios["ventas"].password.startswith("argon2$argon2id$")


def test_cp25_cuenta_bloqueada_tras_5_intentos_solo_en_ese_equipo(client, usuarios):
    taller = {"X-Real-IP": "192.168.1.20"}
    oficina = {"X-Real-IP": "192.168.1.30"}
    for _ in range(5):
        client.post(reverse("login"), {"username": "ventas", "password": "mala"}, headers=taller)
    bloqueada = client.post(reverse("login"), {"username": "ventas", "password": CLAVE}, headers=taller)
    desde_otro_equipo = client.post(reverse("login"), {"username": "ventas", "password": CLAVE}, headers=oficina)
    assert bloqueada.status_code == 429 and "Cuenta bloqueada" in bloqueada.content.decode()
    assert desde_otro_equipo.status_code == 302


def test_cp05_ventas_registra_orden(client, usuarios, tipo):
    respuesta = enviar_orden(entrar(client, usuarios["ventas"]), tipo)
    orden = Orden.objects.get()
    assert respuesta.url == orden.get_absolute_url()
    assert orden.ficha == {"Tallas": "M 10"} and orden.creada_por == usuarios["ventas"]


@pytest.mark.parametrize("cambio", [
    {"producto": ""}, {"cantidad": 0}, {"fecha_entrega": "2000-01-01"}, {"ficha_texto": "sin separador"},
])
def test_cp06_datos_invalidos_muestran_error(client, usuarios, tipo, cambio):
    respuesta = enviar_orden(entrar(client, usuarios["ventas"]), tipo, **cambio)
    assert 'class="error"' in respuesta.content.decode() and not Orden.objects.exists()


def test_cp07_formulario_sin_precios_ni_contactos():
    campos = " ".join(OrdenForm().fields).lower()
    for prohibido in ("precio", "monto", "valor", "telefono", "email", "correo", "contacto", "rut"):
        assert prohibido not in campos


def test_cp09_xss_e_inyeccion_se_guardan_como_texto(client, usuarios, tipo):
    ataque = "<script>alert(1)</script>' OR 1=1 --"
    enviar_orden(entrar(client, usuarios["ventas"]), tipo, producto=ataque, ficha_texto=f"Nota: {ataque}")
    orden = Orden.objects.get()
    html = client.get(orden.get_absolute_url()).content.decode()
    assert orden.producto == ataque
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html


def test_cp10_operario_no_crea_ordenes(client, usuarios, tipo):
    entrar(client, usuarios["op_prod"])
    assert client.get(reverse("orden_nueva")).status_code == 403
    assert enviar_orden(client, tipo).status_code == 403
    assert not Orden.objects.exists()


def test_cp13_operario_termina_su_etapa_desde_mi_area(client, usuarios, orden_en_costura):
    entrar(client, usuarios["op_prod"])
    html = client.get(reverse("mi_area")).content.decode()
    assert orden_en_costura.codigo in html and "Embalaje (Producción)" in html
    respuesta = client.post(reverse("orden_avanzar", args=[orden_en_costura.codigo]),
                            {"etapa": orden_en_costura.etapa_actual_id, "volver": "mi_area"}, follow=True)
    assert respuesta.redirect_chain[-1][0] == reverse("mi_area")
    html = respuesta.content.decode()
    assert f"{orden_en_costura.codigo}: etapa terminada. Sigues con: Embalaje." in html
    assert "Confirmar: terminé Embalaje" in html


def test_cp15_operario_de_otra_area_recibe_403(client, usuarios, orden_en_costura):
    antes = Evento.objects.count()
    respuesta = entrar(client, usuarios["op_subli"]).post(
        reverse("orden_avanzar", args=[orden_en_costura.codigo]), {"etapa": orden_en_costura.etapa_actual_id})
    assert respuesta.status_code == 403 and Evento.objects.count() == antes


def test_cp16_doble_envio_muestra_aviso(client, usuarios, orden_en_costura):
    url = reverse("orden_avanzar", args=[orden_en_costura.codigo])
    datos = {"etapa": orden_en_costura.etapa_actual_id}
    entrar(client, usuarios["op_prod"]).post(url, datos)
    assert "ya fue avanzada" in client.post(url, datos, follow=True).content.decode()


def test_cp17_cada_rol_recibe_403_en_acciones_ajenas(client, usuarios, orden):
    ajenas = {
        "diseno": ["orden_avanzar", "orden_asignar", "orden_reanudar", "diseno_cliente", "orden_editar"],
        "ventas": ["orden_avanzar", "orden_asignar", "orden_reanudar", "diseno_subir"],
        "op_prod": ["orden_asignar", "orden_reanudar", "diseno_subir", "diseno_cliente", "orden_editar"],
    }
    for usuario, acciones in ajenas.items():
        entrar(client, usuarios[usuario])
        assert client.get(reverse("tablero")).status_code == 200
        for accion in acciones:
            respuesta = client.post(reverse(accion, args=[orden.codigo]), {"etapa": 1})
            assert respuesta.status_code == 403, (usuario, accion)


def test_acciones_solo_por_post(client, usuarios, orden):
    assert entrar(client, usuarios["lider"]).get(reverse("orden_asignar", args=[orden.codigo])).status_code == 405


def test_historial_solo_para_administracion(client, usuarios, orden_en_costura):
    url = orden_en_costura.get_absolute_url()
    assert "Historial" not in entrar(client, usuarios["lider"]).get(url).content.decode()
    html = entrar(client, usuarios["admin"]).get(url).content.decode()
    assert "Historial" in html and "Estado: Esperando diseño → En producción" in html


def test_cp20_tablero_muestra_areas_siguiente_y_detenidas(client, usuarios, orden_en_costura):
    services.detener(orden_en_costura, usuarios["op_prod"], "Máquina en mantención")
    html = entrar(client, usuarios["lider"]).get(reverse("tablero")).content.decode()
    assert "Sublimación (0)" in html and "Producción (1)" in html
    assert "Sigue: Embalaje (Producción)" in html
    assert "Trabajos detenidos" in html and "Máquina en mantención" in html
    assert 'hx-trigger="every 5s"' in html


def test_operario_pide_cambio_y_la_lider_lo_ve_aparte(client, usuarios, orden_en_costura):
    entrar(client, usuarios["op_prod"])
    assert "Pedir cambio de operario" in client.get(reverse("mi_area")).content.decode()
    respuesta = client.post(reverse("orden_pedir_cambio", args=[orden_en_costura.codigo]),
                            {"motivo": "Sigue Pedro", "volver": "mi_area"}, follow=True)
    html = respuesta.content.decode()
    assert respuesta.redirect_chain[-1][0] == reverse("mi_area")
    assert "Pediste cambio de operario. Sigues a cargo hasta que la líder reasigne. Motivo: Sigue Pedro" in html and "Pedir cambio de operario" not in html
    html = entrar(client, usuarios["lider"]).get(reverse("tablero")).content.decode()
    assert "Piden cambio de operario (1)" in html and "Sigue Pedro" in html
    html = client.get(orden_en_costura.get_absolute_url()).content.decode()
    assert "op_prod pidió cambio de operario: Sigue Pedro" in html and "Reasignar" in html
    html = entrar(client, usuarios["ventas"]).get(reverse("tablero")).content.decode()
    assert "Piden cambio de operario" not in html


def test_refresco_del_tablero_envia_solo_el_fragmento(client, usuarios, orden_en_costura):
    services.detener(orden_en_costura, usuarios["op_prod"], "Máquina en mantención")
    services.pedir_cambio(orden_en_costura, usuarios["op_prod"], "Sigue Pedro")
    respuesta = entrar(client, usuarios["lider"]).get(reverse("tablero"), HTTP_HX_REQUEST="true")
    html = respuesta.content.decode()
    assert "<html" not in html and "Producción (1)" in html
    assert '<div id="avisos" hx-swap-oob="true">' in html and "Máquina en mantención" in html
    assert "Piden cambio de operario (1)" in html
    assert "HX-Request" in respuesta["Vary"]


def test_refresco_de_mi_area_envia_solo_la_cola(client, usuarios, orden_en_costura):
    respuesta = entrar(client, usuarios["op_prod"]).get(reverse("mi_area"), HTTP_HX_REQUEST="true")
    html = respuesta.content.decode()
    assert "<html" not in html and "Después te toca (0)" in html
    assert "HX-Request" in respuesta["Vary"]


def test_mi_area_avisa_si_la_lider_cambia_el_trabajo_en_curso(
    client, usuarios, orden_en_costura, datos_orden, aceptar_diseno
):
    entrar(client, usuarios["op_prod"])
    url = reverse("mi_area") + f"?actual={orden_en_costura.codigo}"
    assert "cambió tus asignaciones" not in client.get(url).content.decode()
    otra = aceptar_diseno(services.crear_orden(usuarios["ventas"], datos_orden))
    services.asignar(otra, usuarios["lider"], usuarios["op_subli"].pk)
    services.avanzar(otra, usuarios["op_subli"], otra.etapa_actual_id)
    services.asignar(otra, usuarios["lider"], usuarios["op_prod"].pk, prioritaria=True)
    assert "cambió tus asignaciones" in client.get(url).content.decode()


def test_disenador_ve_lo_que_debe_subir(client, usuarios, orden):
    entrar(client, usuarios["diseno"])
    assert orden.codigo in client.get(reverse("mi_area")).content.decode()
    client.post(reverse("diseno_subir", args=[orden.codigo]), {"archivo": archivo_png()})
    html = client.get(reverse("mi_area")).content.decode()
    assert "No hay órdenes esperando diseño" in html and orden.codigo in html


def test_diseno_se_descarga_solo_con_sesion(client, usuarios, orden):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    url = reverse("diseno_archivo", args=[orden.disenos.get().pk])
    respuesta = entrar(client, usuarios["op_prod"]).get(url)
    assert respuesta["Content-Type"] == "image/png" and b"".join(respuesta.streaming_content) == PNG
    client.logout()
    assert client.get(url).status_code == 302


def test_cp26_respuesta_del_cliente_por_formulario(client, usuarios, orden):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    entrar(client, usuarios["ventas"]).post(reverse("diseno_cliente", args=[orden.codigo]), {"decision": "aceptar"})
    orden.refresh_from_db()
    assert orden.estado == Orden.Estado.EN_PRODUCCION
    assert orden.diseno_actual.estado == VersionDiseno.Estado.ACEPTADA


def test_asignar_y_detener_por_formulario(client, usuarios, orden_en_costura):
    url = orden_en_costura.get_absolute_url()
    entrar(client, usuarios["lider"])
    html = client.get(url).content.decode()
    assert "Asignar Costura a" in html and "Ahora:</strong> op_prod termina Costura." in html
    client.post(reverse("orden_asignar", args=[orden_en_costura.codigo]),
                {"operario": usuarios["op_prod2"].pk, "prioritaria": "1"})
    respuesta = client.post(reverse("orden_detener", args=[orden_en_costura.codigo]), {"motivo": ""}, follow=True)
    assert "por qué detiene" in respuesta.content.decode()
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.asignado_a == usuarios["op_prod2"] and orden_en_costura.prioritaria
    assert not orden_en_costura.detenida


def test_cp33_editar_orden_por_formulario(client, usuarios, orden):
    url = reverse("orden_editar", args=[orden.codigo])
    entrar(client, usuarios["ventas"])
    assert "Tallas: S 10, M 40" in client.get(url).content.decode()
    datos = {
        "tipo": orden.tipo_id, "producto": "Polerón azul", "cantidad": 50, "tecnica": "Bordado",
        "materiales": "Algodón", "fecha_entrega": orden.fecha_entrega.isoformat(), "ficha_texto": "Tallas: S 10, M 40",
    }
    respuesta = client.post(url, datos)
    orden.refresh_from_db()
    assert respuesta.url == orden.get_absolute_url() and orden.producto == "Polerón azul"
    assert orden.eventos.last().detalle == {"Producto": "Polerón colegio → Polerón azul"}
    otra_venta = Usuario.objects.create_user("ventas2", password=CLAVE, rol=Rol.VENTAS)
    assert entrar(client, otra_venta).get(url).status_code == 403


def test_cp33_en_produccion_el_tipo_no_se_cambia(client, usuarios, orden_en_produccion):
    respuesta = entrar(client, usuarios["lider"]).get(reverse("orden_editar", args=[orden_en_produccion.codigo]))
    assert respuesta.context["form"].fields["tipo"].disabled


def test_cp24_politica_de_contenido_y_cabeceras(client, usuarios):
    respuesta = entrar(client, usuarios["lider"]).get(reverse("tablero"))
    assert "default-src 'self'" in respuesta["Content-Security-Policy"]
    assert respuesta["X-Frame-Options"] == "DENY" and respuesta["X-Content-Type-Options"] == "nosniff"


def test_cp32_post_sin_token_csrf_es_rechazado(usuarios, orden_en_costura):
    cliente = Client(enforce_csrf_checks=True)
    cliente.force_login(usuarios["lider"])
    url = reverse("orden_asignar", args=[orden_en_costura.codigo])
    respuesta = cliente.post(url, {"operario": usuarios["op_prod2"].pk})
    assert respuesta.status_code == 403


def test_cp32_cookies_de_sesion_y_csrf(client, usuarios, settings):
    respuesta = client.post(reverse("login"), {"username": "lider", "password": CLAVE})
    sesion = respuesta.cookies[settings.SESSION_COOKIE_NAME]
    assert sesion["httponly"] and sesion["samesite"] == "Lax" and settings.SESSION_COOKIE_AGE == 8 * 60 * 60
    assert Client().get(reverse("login")).cookies["csrftoken"]["httponly"]


def test_pagina_404_generica(client, usuarios):
    respuesta = entrar(client, usuarios["lider"]).get("/no-existe/")
    assert respuesta.status_code == 404 and "No encontramos esa página" in respuesta.content.decode()


def test_seed_demo_carga_datos_de_ejemplo(db, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "Demo-Kotoduo-2026")
    call_command("seed_demo")
    assert list(Area.objects.values_list("nombre", flat=True)) == ["Producción", "Sublimación"]
    assert Usuario.objects.count() == 6
    assert Orden.objects.filter(estado=Orden.Estado.EN_PRODUCCION).count() == 3


def test_cp34_tablero_no_repite_consultas_por_tarjeta(
    client, usuarios, datos_orden, aceptar_diseno, django_assert_max_num_queries
):
    for _ in range(10):
        aceptar_diseno(services.crear_orden(usuarios["ventas"], datos_orden))
    entrar(client, usuarios["lider"])
    with django_assert_max_num_queries(15):
        client.get(reverse("tablero"))
