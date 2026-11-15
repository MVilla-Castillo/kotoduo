"""Pruebas unitarias de la ficha semiestructurada (SEG-06): sin base de datos."""
import pytest
from django.core.exceptions import ValidationError

from produccion.forms import interpretar_ficha


def test_ficha_valida_se_convierte_en_diccionario():
    texto = "Tallas: S 10, M 20\n\nColor:  Azul "
    assert interpretar_ficha(texto) == {"Tallas": "S 10, M 20", "Color": "Azul"}


def test_ficha_vacia_es_diccionario_vacio():
    assert interpretar_ficha("") == {} and interpretar_ficha(None) == {}


def test_valor_puede_contener_dos_puntos():
    assert interpretar_ficha("Hora: 10:30") == {"Hora": "10:30"}


@pytest.mark.parametrize("texto", [
    "sin separador",
    "Dato:",
    ": valor",
    "\n".join(f"d{i}: v" for i in range(21)),
    "a: 1\na: 2",
    "x" * 41 + ": v",
    "d: " + "v" * 201,
])
def test_ficha_invalida_lanza_error(texto):
    with pytest.raises(ValidationError):
        interpretar_ficha(texto)
