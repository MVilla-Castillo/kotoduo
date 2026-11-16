from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from cuentas.models import Rol, Usuario
from produccion import services
from produccion.models import Area, EtapaPlantilla, TipoTrabajo

CLAVE = "Prueba-Kotoduo-2026"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64  # basta la firma: el sistema no decodifica la imagen


def archivo_png(nombre="diseno.png"):
    return SimpleUploadedFile(nombre, PNG, content_type="image/png")


@pytest.fixture(autouse=True)
def media_temporal(settings, tmp_path):
    """Los archivos de diseño de las pruebas van a una carpeta temporal."""
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def areas(db):
    """Las dos áreas de Kotoduo (R-05)."""
    return {n: Area.objects.create(nombre=n, orden=i) for i, n in enumerate(["Producción", "Sublimación"], 1)}


@pytest.fixture
def tipo(areas):
    t = TipoTrabajo.objects.create(nombre="Prenda sublimada")
    for sec, (nombre, area) in enumerate([("Sublimado", "Sublimación"), ("Costura", "Producción"),
                                          ("Embalaje", "Producción")], 1):
        EtapaPlantilla.objects.create(tipo=t, secuencia=sec, nombre=nombre, area=areas[area])
    return t


@pytest.fixture
def usuarios(areas):
    datos = {
        "admin": (Rol.ADMIN, None), "lider": (Rol.LIDER, None), "ventas": (Rol.VENTAS, None),
        "diseno": (Rol.DISENO, None), "op_prod": (Rol.OPERARIO, "Producción"),
        "op_prod2": (Rol.OPERARIO, "Producción"), "op_subli": (Rol.OPERARIO, "Sublimación"),
    }
    return {
        nombre: Usuario.objects.create_user(nombre, password=CLAVE, rol=rol, area=areas.get(area))
        for nombre, (rol, area) in datos.items()
    }


@pytest.fixture
def datos_orden(tipo):
    return {
        "tipo": tipo, "producto": "Polerón colegio", "cantidad": 50, "tecnica": "Bordado",
        "materiales": "Polerón algodón", "fecha_entrega": timezone.localdate() + timedelta(days=7),
        "ficha": {"Tallas": "S 10, M 40"},
    }


@pytest.fixture
def orden(usuarios, datos_orden):
    return services.crear_orden(usuarios["ventas"], datos_orden)


@pytest.fixture
def aceptar_diseno(usuarios):
    """Recorre HU05 según R-05: Diseño sube y Ventas registra que el cliente aceptó.
    La orden pasa sola a producción, en su primera etapa y sin asignar."""

    def _aceptar(o):
        services.subir_diseno(o, usuarios["diseno"], archivo_png())
        services.respuesta_cliente(o, usuarios["ventas"], True)
        o.refresh_from_db()
        return o

    return _aceptar


@pytest.fixture
def orden_con_diseno(orden, aceptar_diseno):
    return aceptar_diseno(orden)


@pytest.fixture
def orden_en_proceso(orden_con_diseno, usuarios):
    """La líder asigna Sublimado, el operario lo termina y la líder asigna Costura a op_prod."""
    orden = orden_con_diseno
    services.asignar(orden, usuarios["lider"], usuarios["op_subli"].pk)
    orden.refresh_from_db()
    services.avanzar(orden, usuarios["op_subli"], orden.etapa_actual_id)
    orden.refresh_from_db()
    services.asignar(orden, usuarios["lider"], usuarios["op_prod"].pk)
    orden.refresh_from_db()
    return orden
