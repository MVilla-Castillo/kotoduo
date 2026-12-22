from django.urls import reverse

from cuentas.models import Rol, Usuario
from produccion import services
from produccion.models import Area, TipoTrabajo

from .conftest import CLAVE

PANTALLAS = ["panel", "usuario_nuevo", "area_nueva", "tipo_nuevo"]
NUEVA_CLAVE = "Taller-Kotoduo-77"


def datos_usuario(**cambios):
    datos = {
        "username": "ana", "first_name": "Ana", "last_name": "Pérez", "rol": Rol.OPERARIO,
        "area": "", "is_active": "on", "clave": NUEVA_CLAVE,
    }
    datos.update(cambios)
    return datos


def datos_ruta(nombre, etapas, existentes=0):
    datos = {"nombre": nombre, "activo": "on", "etapas-TOTAL_FORMS": len(etapas), "etapas-INITIAL_FORMS": existentes}
    for indice, (pk, nombre_etapa, area) in enumerate(etapas):
        datos[f"etapas-{indice}-id"] = pk or ""
        datos[f"etapas-{indice}-nombre"] = nombre_etapa
        datos[f"etapas-{indice}-area"] = area.pk if area else ""
    return datos


def test_cp17_admin_de_django_solo_para_desarrolladores(client, usuarios):
    assert client.get("/admin/").status_code == 403
    for usuario in usuarios.values():
        client.force_login(usuario)
        assert client.get("/admin/").status_code == 403, usuario.username
        assert client.get("/admin/login/").status_code == 403, usuario.username
    desarrollador = Usuario.objects.create_superuser("dev", password=CLAVE)
    client.force_login(desarrollador)
    assert client.get("/admin/").status_code == 200


def test_cp17_solo_administracion_entra_a_su_panel(client, usuarios):
    for pantalla in PANTALLAS:
        assert client.get(reverse(pantalla)).status_code == 302
    for nombre in ["lider", "ventas", "diseno", "op_prod"]:
        client.force_login(usuarios[nombre])
        for pantalla in PANTALLAS:
            assert client.get(reverse(pantalla)).status_code == 403, (nombre, pantalla)
    client.force_login(usuarios["admin"])
    for pantalla in PANTALLAS:
        assert client.get(reverse(pantalla)).status_code == 200
    assert 'href="/administracion/"' in client.get(reverse("tablero")).content.decode()


def test_cp37_administracion_crea_usuario_con_rol_y_area(client, usuarios, areas):
    client.force_login(usuarios["admin"])
    html = client.post(reverse("usuario_nuevo"), datos_usuario()).content.decode()
    assert "El operario debe tener un área." in html
    client.post(reverse("usuario_nuevo"), datos_usuario(area=areas["Producción"].pk, clave="12345678"))
    assert not Usuario.objects.filter(username="ana").exists()
    respuesta = client.post(reverse("usuario_nuevo"), datos_usuario(area=areas["Producción"].pk))
    assert respuesta.status_code == 302
    ana = Usuario.objects.get(username="ana")
    assert ana.rol == Rol.OPERARIO and ana.area == areas["Producción"]
    assert ana.password.startswith("argon2") and ana.check_password(NUEVA_CLAVE)
    assert not ana.is_staff and not ana.is_superuser


def test_cp37_administracion_desactiva_y_cambia_la_clave(client, usuarios):
    operario = usuarios["op_prod"]
    url = reverse("usuario_editar", args=[operario.pk])
    datos = datos_usuario(username="op_prod", area=operario.area_id, clave="")
    del datos["is_active"]
    client.force_login(usuarios["admin"])
    client.post(url, datos)
    operario.refresh_from_db()
    assert not operario.is_active and operario.check_password(CLAVE)
    client.post(url, datos_usuario(username="op_prod", area=operario.area_id))
    operario.refresh_from_db()
    assert operario.is_active and operario.check_password(NUEVA_CLAVE)


def test_cp37_administracion_no_se_bloquea_ni_toca_desarrolladores(client, usuarios):
    admin = usuarios["admin"]
    client.force_login(admin)
    datos = datos_usuario(username="admin", rol=Rol.VENTAS, clave="")
    html = client.post(reverse("usuario_editar", args=[admin.pk]), datos).content.decode()
    assert "No puede quitarse el rol de Administración" in html
    admin.refresh_from_db()
    assert admin.rol == Rol.ADMIN
    desarrollador = Usuario.objects.create_superuser("dev", password=CLAVE)
    assert client.get(reverse("usuario_editar", args=[desarrollador.pk])).status_code == 404
    assert desarrollador not in client.get(reverse("panel")).context["usuarios"]


def test_administracion_desbloquea_una_cuenta(client, usuarios, caplog):
    taller = {"X-Real-IP": "192.168.1.20"}
    for _ in range(5):
        client.post(reverse("login"), {"username": "op_prod", "password": "mala"}, headers=taller)
    client.force_login(usuarios["admin"])
    html = client.get(reverse("panel")).content.decode()
    assert html.count("Bloqueada") == 1 and "Desbloquear" in html
    with caplog.at_level("INFO", logger="seguridad"):
        respuesta = client.post(reverse("usuario_desbloquear", args=[usuarios["op_prod"].pk]), follow=True)
    assert "Cuenta op_prod desbloqueada" in respuesta.content.decode() and "Bloqueada" not in respuesta.content.decode()
    assert "DESBLOQUEO usuario=op_prod por=admin" in caplog.text
    client.logout()
    entrada = client.post(reverse("login"), {"username": "op_prod", "password": CLAVE}, headers=taller)
    assert entrada.status_code == 302


def test_cp19_area_tipo_y_ruta_desde_el_panel(client, usuarios, areas, datos_orden, aceptar_diseno):
    client.force_login(usuarios["admin"])
    client.post(reverse("area_nueva"), {"nombre": "Grabado"})
    grabado = Area.objects.get(nombre="Grabado")
    client.post(reverse("area_editar", args=[grabado.pk]), {"nombre": "Grabado láser"})
    grabado.refresh_from_db()
    assert grabado.nombre == "Grabado láser"
    etapas = [(None, "Grabar", grabado), (None, "Embalar", areas["Producción"]), (None, "", None)]
    client.post(reverse("tipo_nuevo"), datos_ruta("Souvenir", etapas))
    souvenir = TipoTrabajo.objects.get(nombre="Souvenir")
    assert list(souvenir.etapas.values_list("secuencia", "nombre")) == [(1, "Grabar"), (2, "Embalar")]
    orden = aceptar_diseno(services.crear_orden(usuarios["ventas"], {**datos_orden, "tipo": souvenir}))
    assert orden.etapa_actual.area == grabado


def test_cp19_ruta_exige_una_etapa_y_agrega_al_final(client, usuarios, areas, tipo):
    client.force_login(usuarios["admin"])
    respuesta = client.post(reverse("tipo_nuevo"), datos_ruta("Vacío", [(None, "", None)]))
    assert respuesta.status_code == 200 and not TipoTrabajo.objects.filter(nombre="Vacío").exists()
    etapas = [(etapa.pk, etapa.nombre, etapa.area) for etapa in tipo.etapas.all()]
    etapas.append((None, "Control de calidad", areas["Producción"]))
    client.post(reverse("tipo_editar", args=[tipo.pk]), datos_ruta(tipo.nombre, etapas, existentes=3))
    assert list(tipo.etapas.values_list("secuencia", "nombre")) == [
        (1, "Sublimado"), (2, "Costura"), (3, "Embalaje"), (4, "Control de calidad"),
    ]
