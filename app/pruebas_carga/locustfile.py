import csv
import os
import re
import time

from locust import HttpUser, between, constant, events, task

CLAVE = os.environ["DEMO_PASSWORD"]
pendientes = {}
registro = None
entorno = None


@events.init.add_listener
def abrir_registro(environment, **kwargs):
    global registro, entorno
    entorno = environment
    archivo = open(os.environ.get("REGISTRO", "registro.csv"), "w", newline="", buffering=1)
    registro = csv.writer(archivo)
    registro.writerow(["segundo", "usuarios", "nombre", "ms", "ok"])


@events.request.add_listener
def anotar(name, response_time, exception, **kwargs):
    registro.writerow([round(time.time(), 1), entorno.runner.user_count, name, round(response_time), exception is None])


def medir(nombre, inicio):
    events.request.fire(
        request_type="MEDICION", name=nombre, response_time=(time.time() - inicio) * 1000,
        response_length=0, exception=None, context={},
    )


def buscar(patron, texto):
    encontrado = re.search(patron, texto)
    return encontrado.group(1) if encontrado else None


def orden_sin_asignar(tablero):
    for tarjeta in tablero.split('<a class="orden')[1:]:
        tarjeta = tarjeta.split("</a>")[0]
        if "Sin asignar" in tarjeta:
            return buscar(r'href="([^"]+)"', tarjeta)
    return None


def etapas_en_tablero(tablero):
    etapas = {}
    for tarjeta in tablero.split('<a class="orden')[1:]:
        tarjeta = tarjeta.split("</a>")[0]
        etapas[buscar(r"<strong>([^<]+)</strong>", tarjeta)] = buscar(r'<span class="etapa">([^<]+)</span>', tarjeta)
    return etapas


class Usuario(HttpUser):
    abstract = True
    cuentas = []

    def on_start(self):
        cuenta = self.cuentas.pop(0)
        self.cuentas.append(cuenta)
        self.client.headers["Referer"] = self.host + "/"
        login = self.client.get("/cuentas/login/", name="login").text
        token = buscar(r'name="csrfmiddlewaretoken" value="([^"]+)"', login)
        datos = {"username": cuenta, "password": CLAVE, "csrfmiddlewaretoken": token}
        self.client.post("/cuentas/login/", datos, name="login")

    def enviar(self, url, datos, nombre):
        token = self.client.cookies.get("csrftoken", "")
        datos["csrfmiddlewaretoken"] = token
        return self.client.post(url, datos, name=nombre, headers={"X-CSRFToken": token})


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
        nombre_etapa = buscar(r'<p class="grande"><a href="[^"]+">[^<]+</a> · ([^\n<]+)', pagina)
        if url_terminar and etapa:
            codigo = buscar(r"/ordenes/([^/]+)/avanzar/", url_terminar)
            inicio = time.time()
            respuesta = self.enviar(url_terminar, {"etapa": etapa, "volver": "mi_area"}, "terminar")
            if f"{codigo}: etapa terminada" in respuesta.text:
                pendientes[codigo] = (inicio, nombre_etapa.strip())
                medir("terminar_ok", inicio)


class Observador(Usuario):
    fixed_count = 1
    wait_time = constant(5)
    cuentas = ["lider"]

    @task
    def mirar_tablero(self):
        tablero = self.client.get("/tablero/", headers={"HX-Request": "true"}, name="tablero").text
        etapas = etapas_en_tablero(tablero)
        for codigo, (inicio, etapa) in list(pendientes.items()):
            if etapas.get(codigo) != etapa:
                medir("avance_en_tablero", inicio)
                del pendientes[codigo]
