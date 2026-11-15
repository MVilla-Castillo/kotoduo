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
    return {n: Area.objects.create(nombre=n, orden=i) for i, n in enumerate(["Diseño", "Bordado", "Terminación"], 1)}


@pytest.fixture
def tipo(areas):
    t = TipoTrabajo.objects.create(nombre="Prenda bordada")
    for sec, (nombre, area) in enumerate([("Ponchado", "Diseño"), ("Bordado", "Bordado"), ("Embalaje", "Terminación")], 1):
        EtapaPlantilla.objects.create(tipo=t, secuencia=sec, nombre=nombre, area=areas[area])
    return t


@pytest.fixture
def usuarios(areas):
    datos = {
        "admin": (Rol.ADMIN, None), "coord": (Rol.COORDINACION, None), "ventas": (Rol.VENTAS, None),
        "diseno": (Rol.DISENO, "Diseño"), "op_bordado": (Rol.OPERARIO, "Bordado"),
        "op_bordado2": (Rol.OPERARIO, "Bordado"), "op_terminacion": (Rol.OPERARIO, "Terminación"),
        "pantalla": (Rol.PANTALLA, None),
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
    """Recorre el flujo de HU05: Diseño sube, Coordinación valida y Ventas registra la aceptación."""

    def _aceptar(o):
        services.subir_diseno(o, usuarios["diseno"], archivo_png())
        services.validar_diseno(o, usuarios["coord"], True)
        services.respuesta_cliente(o, usuarios["ventas"], True)
        o.refresh_from_db()
        return o

    return _aceptar


@pytest.fixture
def orden_con_diseno(orden, aceptar_diseno):
    return aceptar_diseno(orden)


@pytest.fixture
def orden_en_bordado(orden_con_diseno, usuarios):
    """Orden liberada y avanzada por Diseño: queda en la etapa Bordado."""
    orden = orden_con_diseno
    services.liberar(orden, usuarios["coord"])
    orden.refresh_from_db()
    services.avanzar(orden, usuarios["diseno"], orden.etapa_actual_id)
    orden.refresh_from_db()
    return orden
