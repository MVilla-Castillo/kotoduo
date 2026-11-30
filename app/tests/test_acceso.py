"""CP-25: bloqueo de la cuenta tras intentos fallidos (SEG-08).

Se prueba contra el login real de Django, con `django-axes` en la cadena de
autenticación. El bloqueo es por combinación usuario + IP, para no dejar fuera a
todo el taller cuando varias personas comparten la misma salida a internet.
"""
from datetime import timedelta

from axes.models import AccessAttempt
from django.urls import reverse
from django.utils import timezone

from .conftest import CLAVE

INCORRECTA = "clave-equivocada"


def _login(client, usuario, clave):
    return client.post(reverse("login"), {"username": usuario, "password": clave})


def _fallar(client, usuario, veces):
    for _ in range(veces):
        r = _login(client, usuario, INCORRECTA)
        assert r.status_code == 200  # el intento fallido normal no bloquea todavía


def _bloquear(client, usuario):
    """Deja la cuenta bloqueada: los primeros 4 fallos son normales y el 5.º bloquea."""
    _fallar(client, usuario, 4)
    r = _login(client, usuario, INCORRECTA)
    assert r.status_code == 429


def test_cp25_bloquea_tras_cinco_intentos_y_rechaza_clave_correcta(client, usuarios):
    _bloquear(client, "op_bordado")

    r = _login(client, "op_bordado", CLAVE)
    assert r.status_code == 429
    assert "Demasiados intentos fallidos" in r.content.decode()
    assert not client.session.get("_auth_user_id")
    assert AccessAttempt.objects.filter(username="op_bordado").exists()


def test_cp25_bloqueo_es_por_usuario_e_ip_no_por_ip_sola(client, usuarios):
    _bloquear(client, "op_bordado")

    # Otro usuario del mismo taller/IP puede seguir entrando.
    r = _login(client, "op_terminacion", CLAVE)
    assert r.status_code == 302
    assert client.session.get("_auth_user_id") == str(usuarios["op_terminacion"].pk)


def test_cp25_tras_el_tiempo_de_espera_permite_entrar(client, usuarios):
    _bloquear(client, "op_bordado")
    assert _login(client, "op_bordado", CLAVE).status_code == 429

    # Se envejecen los intentos más allá de los 15 minutos de espera.
    AccessAttempt.objects.filter(username="op_bordado").update(
        attempt_time=timezone.now() - timedelta(minutes=16)
    )

    r = _login(client, "op_bordado", CLAVE)
    assert r.status_code == 302
    assert client.session.get("_auth_user_id") == str(usuarios["op_bordado"].pk)


def test_cp25_login_exitoso_reinicia_el_contador(client, usuarios):
    _fallar(client, "op_bordado", 4)
    assert _login(client, "op_bordado", CLAVE).status_code == 302
    client.logout()

    # Si el contador no se hubiera reiniciado, el segundo intento fallido
    # habría alcanzado el límite y el login siguiente estaría bloqueado.
    _fallar(client, "op_bordado", 4)
    assert _login(client, "op_bordado", CLAVE).status_code == 302


def test_cp25_administracion_puede_revisar_los_intentos(client, usuarios):
    _bloquear(client, "op_bordado")

    client.force_login(usuarios["admin"])
    r = client.get(reverse("admin:axes_accessattempt_changelist"))
    assert r.status_code == 200
    assert "op_bordado" in r.content.decode()
