"""CP-23 · Prueba de rendimiento (RNF03, RNF10) con Locust.

Perfil: usuarios con el tablero abierto (refresco HTMX cada 5 s), la líder que asigna
cada etapa sin responsable y operarios que terminan lo asignado (flujo R-05). Requiere el servidor en marcha
con datos de carga (200 órdenes ficticias) y DEMO_PASSWORD en el entorno.

Uso:
  locust -f pruebas_carga/locustfile.py --host http://127.0.0.1:8000 \
         --headless -u 20 -r 5 -t 10m --csv cp23
"""
import os
import re

from locust import HttpUser, between, task

CLAVE = os.environ["DEMO_PASSWORD"]
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="([^"]+)"')
AVANZAR = re.compile(r'action="(/ordenes/[^"]+/avanzar/)".*?name="etapa_esperada" value="(\d+)"', re.S)
POR_ASIGNAR = re.compile(r'<a href="(/ordenes/[^"]+/)">[^<]+</a>[^<]*: Asignar ')
ASIGNAR = re.compile(r'action="(/ordenes/[^"]+/asignar/)".*?<option value="(\d+)"', re.S)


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
    cuentas = ["admin", "ventas", "diseno"]

    @task
    def refrescar(self):
        self.client.get("/tablero/parcial/", headers={"HX-Request": "true"}, name="/tablero/parcial/")


class Lider(Base):
    """La líder asigna cada etapa sin responsable al primer operario del área (R-05)."""
    weight = 1
    wait_time = between(3, 6)
    cuentas = ["lider"]

    @task
    def asignar(self):
        html = self.client.get("/tablero/parcial/", headers={"HX-Request": "true"}, name="/tablero/parcial/").text
        if m := POR_ASIGNAR.search(html):
            detalle = self.client.get(m.group(1), name="/ordenes/[codigo]/").text
            if a := ASIGNAR.search(detalle):
                self.enviar(a.group(1), {"persona": a.group(2)}, "/ordenes/[codigo]/asignar/")


class Operario(Base):
    weight = 1
    wait_time = between(2, 5)
    cuentas = ["op_produccion", "op_sublimacion"]

    @task
    def trabajar(self):
        html = self.client.get("/mi-area/", name="/mi-area/").text
        if m := AVANZAR.search(html):  # solo lo que la líder le asignó
            self.enviar(m.group(1), {"etapa_esperada": m.group(2), "next": "/mi-area/"},
                        "/ordenes/[codigo]/avanzar/")
