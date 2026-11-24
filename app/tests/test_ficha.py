import pytest
from django.core.exceptions import ValidationError

from produccion.forms import escribir_ficha, leer_ficha


def test_ficha_valida_se_convierte_en_diccionario():
    assert leer_ficha("Tallas: S 10, M 20\n\nColor:  Azul ") == {"Tallas": "S 10, M 20", "Color": "Azul"}


def test_ficha_vacia_y_valor_con_dos_puntos():
    assert leer_ficha("") == {}
    assert leer_ficha("Hora: 10:30") == {"Hora": "10:30"}


def test_borde_20_lineas_y_largos_maximos_se_aceptan():
    assert len(leer_ficha("\n".join(f"d{i}: v" for i in range(20)))) == 20
    assert leer_ficha("x" * 40 + ": " + "v" * 200)


def test_ficha_ida_y_vuelta():
    ficha = {"Tallas": "M 10", "Color": "Rojo"}
    assert leer_ficha(escribir_ficha(ficha)) == ficha


@pytest.mark.parametrize("texto", [
    "sin separador",
    "Dato:",
    ": valor",
    "\n".join(f"d{i}: v" for i in range(21)),
    "a: 1\na: 2",
    "x" * 41 + ": v",
    "d: " + "v" * 201,
])
def test_cp08_ficha_invalida_se_rechaza(texto):
    with pytest.raises(ValidationError):
        leer_ficha(texto)
