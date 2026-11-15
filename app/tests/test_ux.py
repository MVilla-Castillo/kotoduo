"""Ajustes de la revisión UX/UI (R-10 a R-14): jerarquía de acciones, urgencia, columnas vacías y textos."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from produccion import services
from produccion.models import Orden


def test_r10_terminar_trabajo_ajeno_es_secundario(client, usuarios, orden_en_bordado):
    services.tomar(orden_en_bordado, usuarios["op_bordado"])
    client.force_login(usuarios["coord"])
    html = client.get(orden_en_bordado.get_absolute_url()).content.decode()
    assert 'btn btn-secundario btn-bloque">Terminar etapa en nombre de op_bordado' in html
    client.force_login(usuarios["op_bordado"])
    html = client.get(orden_en_bordado.get_absolute_url()).content.decode()
    assert 'btn btn-primario btn-bloque">Terminar etapa</summary>' in html


def test_r11_columnas_vacias_se_juntan_salvo_la_propia(client, usuarios, orden_en_bordado):
    client.force_login(usuarios["coord"])
    html = client.get(reverse("tablero")).content.decode()
    assert "<h2>Bordado" in html  # tiene trabajo: columna propia
    assert "<li>Diseño</li>" in html and "<li>Terminación</li>" in html  # sin trabajo: en la lista
    assert "<li>Pendientes de liberación</li>" in html and "<li>Terminadas recientes</li>" in html
    client.force_login(usuarios["op_terminacion"])
    html = client.get(reverse("tablero")).content.decode()
    assert 'columna columna-propia">\n  <h2>Terminación' in html  # la de su área se ve aunque esté vacía
    assert "<li>Terminación</li>" not in html


def test_r12_aviso_de_entrega_por_vencer(orden):
    hoy = timezone.localdate()
    casos = {-1: "Atrasada", 0: "Vence hoy", 1: "Vence mañana", 2: "Vence en 2 días", 3: ""}
    for dias, texto in casos.items():
        orden.fecha_entrega = hoy + timedelta(days=dias)
        assert orden.aviso_entrega == texto
    orden.estado = Orden.Estado.TERMINADA
    orden.fecha_entrega = hoy - timedelta(days=1)
    assert orden.aviso_entrega == ""


def test_r12_tarjeta_muestra_vence_pronto(client, usuarios, orden):
    Orden.objects.filter(pk=orden.pk).update(fecha_entrega=timezone.localdate() + timedelta(days=1))
    client.force_login(usuarios["coord"])
    html = client.get(reverse("tablero")).content.decode()
    assert "orden por-vencer" in html and "Vence mañana" in html


def test_r13_disenos_por_subir_van_primero(client, usuarios, orden):
    client.force_login(usuarios["diseno"])
    html = client.get(reverse("mi_area")).content.decode()
    assert html.index("Diseños por subir") < html.index("En curso")


def test_r14_barra_no_repite_nombre_y_rol(usuarios):
    assert usuarios["coord"].rotulo == "coord · Coordinación"
    usuarios["op_bordado"].first_name, usuarios["op_bordado"].last_name = "Juan", "Pérez"
    assert usuarios["op_bordado"].rotulo == "Juan Pérez · Bordado"
    usuarios["pantalla"].first_name, usuarios["pantalla"].last_name = "Pantalla", "del taller"
    assert usuarios["pantalla"].rotulo == "Pantalla del taller"


def test_textos_de_formulario_y_estados_vacios(client, usuarios):
    client.force_login(usuarios["ventas"])
    assert "Elige el tipo de trabajo" in client.get(reverse("orden_nueva")).content.decode()
    client.force_login(usuarios["op_terminacion"])
    html = client.get(reverse("mi_area")).content.decode()
    assert "Toma el siguiente disponible" not in html
    assert "Esta lista se actualiza sola" in html


def test_pantalla_del_taller_escala_desde_html(client, usuarios):
    client.force_login(usuarios["pantalla"])
    assert '<html lang="es" class="modo-pantalla">' in client.get(reverse("tablero")).content.decode()
