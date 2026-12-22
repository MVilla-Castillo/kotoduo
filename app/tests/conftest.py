from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from cuentas.models import Rol, Usuario
from produccion import services
from produccion.models import Area, Etapa, TipoTrabajo

CLAVE = "Prueba-Kotoduo-2026"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def archivo_png(nombre="diseno.png"):
    return SimpleUploadedFile(nombre, PNG, content_type="image/png")


@pytest.fixture(autouse=True)
def media_temporal(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.RESPALDOS_DIR = tmp_path / "respaldos"


@pytest.fixture
def areas(db):
    return {nombre: Area.objects.create(nombre=nombre) for nombre in ["Producción", "Sublimación"]}


@pytest.fixture
def tipo(areas):
    tipo = TipoTrabajo.objects.create(nombre="Prenda sublimada")
    etapas = [("Sublimado", "Sublimación"), ("Costura", "Producción"), ("Embalaje", "Producción")]
    for secuencia, (nombre, area) in enumerate(etapas, 1):
        Etapa.objects.create(tipo=tipo, secuencia=secuencia, nombre=nombre, area=areas[area])
    return tipo


@pytest.fixture
def usuarios(areas):
    datos = {
        "admin": (Rol.ADMIN, None),
        "lider": (Rol.LIDER, None),
        "ventas": (Rol.VENTAS, None),
        "diseno": (Rol.DISENO, None),
        "op_prod": (Rol.OPERARIO, "Producción"),
        "op_prod2": (Rol.OPERARIO, "Producción"),
        "op_subli": (Rol.OPERARIO, "Sublimación"),
    }
    return {
        nombre: Usuario.objects.create_user(nombre, password=CLAVE, rol=rol, area=areas.get(area))
        for nombre, (rol, area) in datos.items()
    }


@pytest.fixture
def datos_orden(tipo):
    return {
        "tipo": tipo, "producto": "Polerón colegio", "cantidad": 50, "tecnica": "Bordado",
        "materiales": "Algodón", "fecha_entrega": timezone.localdate() + timedelta(days=7),
        "ficha": {"Tallas": "S 10, M 40"},
    }


@pytest.fixture
def orden(usuarios, datos_orden):
    return services.crear_orden(usuarios["ventas"], datos_orden)


@pytest.fixture
def aceptar_diseno(usuarios):
    def aceptar(orden):
        services.subir_diseno(orden, usuarios["diseno"], archivo_png())
        services.respuesta_cliente(orden, usuarios["ventas"], True)
        orden.refresh_from_db()
        return orden

    return aceptar


@pytest.fixture
def orden_en_produccion(orden, aceptar_diseno):
    return aceptar_diseno(orden)


@pytest.fixture
def orden_en_costura(orden_en_produccion, usuarios):
    orden = orden_en_produccion
    services.asignar(orden, usuarios["lider"], usuarios["op_subli"].pk)
    services.avanzar(orden, usuarios["op_subli"], orden.etapa_actual_id)
    services.asignar(orden, usuarios["lider"], usuarios["op_prod"].pk)
    orden.refresh_from_db()
    return orden
