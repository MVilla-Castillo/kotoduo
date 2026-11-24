import os
import re

from locust import HttpUser, between, task

CLAVE = os.environ["DEMO_PASSWORD"]


def buscar(patron, texto):
    encontrado = re.search(patron, texto)
    return encontrado.group(1) if encontrado else None


def orden_sin_asignar(tablero):
    for tarjeta in tablero.split('<a class="orden')[1:]:
        tarjeta = tarjeta.split("</a>")[0]
        if "Sin asignar" in tarjeta:
            return buscar(r'href="([^"]+)"', tarjeta)
    return None


class Usuario(HttpUser):
    abstract = True
    cuentas = []

    def on_start(self):
        cuenta = self.cuentas.pop(0)
        self.cuentas.append(cuenta)
        login = self.client.get("/cuentas/login/", name="login").text
        token = buscar(r'name="csrfmiddlewaretoken" value="([^"]+)"', login)
        datos = {"username": cuenta, "password": CLAVE, "csrfmiddlewaretoken": token}
        self.client.post("/cuentas/login/", datos, name="login")

    def enviar(self, url, datos, nombre):
        token = self.client.cookies.get("csrftoken", "")
        datos["csrfmiddlewaretoken"] = token
        self.client.post(url, datos, name=nombre, headers={"X-CSRFToken": token})


class Tablero(Usuario):
    weight = 4
    wait_time = between(4, 6)
    cuentas = ["admin", "ventas", "diseno"]

    @task
    def refrescar(self):
        self.client.get("/tablero/", headers={"HX-Request": "true"}, name="tablero")


class Lider(Usuario):
    weight = 1
    wait_time = between(3, 6)
    cuentas = ["lider"]

    @task
    def asignar(self):
        tablero = self.client.get("/tablero/", headers={"HX-Request": "true"}, name="tablero").text
        url_orden = orden_sin_asignar(tablero)
        if url_orden:
            detalle = self.client.get(url_orden, name="detalle").text
            operario = buscar(r'<option value="(\d+)"', detalle)
            if operario:
                self.enviar(url_orden + "asignar/", {"operario": operario}, "asignar")


class Operario(Usuario):
    weight = 1
    wait_time = between(2, 5)
    cuentas = ["op_produccion", "op_sublimacion"]

    @task
    def terminar(self):
        pagina = self.client.get("/mi-area/", name="mi_area").text
        url_terminar = buscar(r'action="(/ordenes/[^"]+/avanzar/)"', pagina)
        etapa = buscar(r'name="etapa" value="(\d+)"', pagina)
        if url_terminar and etapa:
            self.enviar(url_terminar, {"etapa": etapa, "volver": "mi_area"}, "terminar")
