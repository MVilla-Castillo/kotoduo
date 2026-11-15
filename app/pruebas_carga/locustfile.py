"""CP-23 · Prueba de rendimiento (RNF03, RNF10) con Locust.

Perfil: 80 % de usuarios con el tablero abierto (refresco HTMX cada 5 s) y 20 % de
operarios que abren Mi área, toman y terminan etapas. Requiere el servidor en marcha
con datos de carga (200 órdenes ficticias) y DEMO_PASSWORD en el entorno.

Uso:
  locust -f pruebas_carga/locustfile.py --host http://127.0.0.1:8000 \
         --headless -u 20 -r 5 -t 10m --csv ../docs/evidencias/cp23
"""
import os
import re

from locust import HttpUser, between, task

CLAVE = os.environ["DEMO_PASSWORD"]
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="([^"]+)"')
AVANZAR = re.compile(r'action="(/ordenes/[^"]+/avanzar/)".*?name="etapa_esperada" value="(\d+)"', re.S)
TOMAR = re.compile(r'action="(/ordenes/[^"]+/tomar/)"')


class Base(HttpUser):
    abstract = True
    cuentas: list[str] = []
    asignadas = 0

    def on_start(self):
        cls = type(self)
        usuario = cls.cuentas[cls.asignadas % len(cls.cuentas)]
        cls.asignadas += 1
        token = CSRF.search(self.client.get("/cuentas/login/", name="login").text).group(1)
        self.client.post("/cuentas/login/", {"username": usuario, "password": CLAVE,
                                             "csrfmiddlewaretoken": token}, name="login")

    def enviar(self, url, datos, nombre):
        return self.client.post(url, datos, name=nombre,
                                headers={"X-CSRFToken": self.client.cookies.get("csrftoken", "")})


class Tablero(Base):
    weight = 4
    wait_time = between(4, 6)
    cuentas = ["coordinacion", "pantalla", "admin", "ventas"]

    @task
    def refrescar(self):
        self.client.get("/tablero/parcial/", headers={"HX-Request": "true"}, name="/tablero/parcial/")


class Operario(Base):
    weight = 1
    wait_time = between(2, 5)
    cuentas = ["diseno", "op_confeccion", "op_bordado", "op_sublimacion",
               "op_impresion", "op_grabado", "op_terminacion", "op_instalacion"]

    @task
    def trabajar(self):
        html = self.client.get("/mi-area/", name="/mi-area/").text
        if m := AVANZAR.search(html):
            self.enviar(m.group(1), {"etapa_esperada": m.group(2), "next": "/mi-area/"},
                        "/ordenes/[codigo]/avanzar/")
        elif m := TOMAR.search(html):
            self.enviar(m.group(1), {"next": "/mi-area/"}, "/ordenes/[codigo]/tomar/")
