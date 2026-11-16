"""Ajustes de la revisión interna UX/UI (RI-08 a RI-14): jerarquía de acciones, urgencia, columnas vacías y textos."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from produccion import services
from produccion.models import Orden


def test_ri08_terminar_trabajo_ajeno_es_secundario(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["lider"])
    html = client.get(orden_en_proceso.get_absolute_url()).content.decode()
    assert 'btn btn-secundario btn-bloque">Terminar etapa en nombre de op_prod' in html
    client.force_login(usuarios["op_prod"])
    html = client.get(orden_en_proceso.get_absolute_url()).content.decode()
    assert 'btn btn-primario btn-bloque">Terminar etapa</summary>' in html


def test_ri09_columnas_vacias_se_juntan_salvo_la_propia(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["lider"])
    html = client.get(reverse("tablero")).content.decode()
    assert "<h2>Producción" in html  # tiene trabajo: columna propia
    assert "<li>Sublimación</li>" in html  # sin trabajo: en la lista
    assert "<li>Esperando diseño</li>" in html and "<li>Terminadas recientes</li>" in html
    client.force_login(usuarios["op_subli"])
    html = client.get(reverse("tablero")).content.decode()
    assert 'columna columna-propia">\n  <h2>Sublimación' in html  # la de su área se ve aunque esté vacía
    assert "<li>Sublimación</li>" not in html


def test_ri10_aviso_de_entrega_por_vencer(orden):
    hoy = timezone.localdate()
    casos = {-1: "Atrasada", 0: "Vence hoy", 1: "Vence mañana", 2: "Vence en 2 días", 3: ""}
    for dias, texto in casos.items():
        orden.fecha_entrega = hoy + timedelta(days=dias)
        assert orden.aviso_entrega == texto
    orden.estado = Orden.Estado.TERMINADA
    orden.fecha_entrega = hoy - timedelta(days=1)
    assert orden.aviso_entrega == ""


def test_ri10_tarjeta_muestra_vence_pronto(client, usuarios, orden):
    Orden.objects.filter(pk=orden.pk).update(fecha_entrega=timezone.localdate() + timedelta(days=1))
    client.force_login(usuarios["lider"])
    html = client.get(reverse("tablero")).content.decode()
    assert "orden por-vencer" in html and "Vence mañana" in html


def test_ri11_disenos_por_subir_van_primero(client, usuarios, orden):
    client.force_login(usuarios["diseno"])
    html = client.get(reverse("mi_area")).content.decode()
    assert html.index("Diseños por subir") < html.index("Esperando al cliente")


def test_ri12_barra_no_repite_nombre_y_rol(usuarios):
    assert usuarios["lider"].rotulo == "lider · Líder de producción"
    usuarios["op_prod"].first_name, usuarios["op_prod"].last_name = "Juan", "Pérez"
    assert usuarios["op_prod"].rotulo == "Juan Pérez · Producción"


def test_textos_de_formulario_y_estados_vacios(client, usuarios):
    client.force_login(usuarios["ventas"])
    assert "Elige el tipo de trabajo" in client.get(reverse("orden_nueva")).content.decode()
    client.force_login(usuarios["op_subli"])
    html = client.get(reverse("mi_area")).content.decode()
    assert "Toma el siguiente disponible" not in html
    assert "Esta lista se actualiza sola" in html

