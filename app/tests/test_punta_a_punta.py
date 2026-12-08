from datetime import timedelta

from django.test import Client
from django.urls import reverse
from django.utils import timezone

from produccion.models import Evento, Orden

from .conftest import CLAVE, archivo_png


def iniciar_sesion(nombre):
    cliente = Client()
    respuesta = cliente.post(reverse("login"), {"username": nombre, "password": CLAVE})
    assert respuesta.status_code == 302
    return cliente


def terminar_etapa(operario, orden):
    orden.refresh_from_db()
    datos = {"etapa": orden.etapa_actual_id}
    respuesta = operario.post(reverse("orden_avanzar", args=[orden.codigo]), datos, follow=True)
    return respuesta.content.decode()


def test_cada_rol_sabe_que_sigue_y_la_lider_asigna_solo_al_cambiar_de_area(usuarios, tipo):
    ventas = iniciar_sesion("ventas")
    diseno = iniciar_sesion("diseno")
    lider = iniciar_sesion("lider")
    op_subli = iniciar_sesion("op_subli")
    op_prod = iniciar_sesion("op_prod")

    ventas.post(reverse("orden_nueva"), {
        "tipo": tipo.pk, "producto": "Camiseta sublimada", "cantidad": 20, "tecnica": "Sublimación",
        "materiales": "Poliéster", "fecha_entrega": (timezone.localdate() + timedelta(days=5)).isoformat(),
        "ficha_texto": "Tallas: M 20",
    })
    orden = Orden.objects.get()
    respuesta = diseno.post(reverse("diseno_subir", args=[orden.codigo]), {"archivo": archivo_png()}, follow=True)
    assert respuesta.redirect_chain[-1][0] == reverse("mi_area")
    html = respuesta.content.decode()
    assert f"{orden.codigo}: diseño subido. Ahora: Ventas registra la respuesta del cliente." in html
    assert "Esperan respuesta del cliente (1)" in ventas.get(reverse("tablero")).content.decode()
    respuesta = ventas.post(reverse("diseno_cliente", args=[orden.codigo]), {"decision": "aceptar"}, follow=True)
    html = respuesta.content.decode()
    assert f"{orden.codigo}: el cliente aceptó el diseño. Ahora: op_subli termina Sublimado." in html

    html = terminar_etapa(op_subli, orden)
    assert f"{orden.codigo}: etapa terminada. Ahora: La líder de producción asigna Costura" in html
    orden.refresh_from_db()
    assert (orden.etapa_actual.nombre, orden.asignado_a) == ("Costura", None)
    assert "Por asignar (1)" in lider.get(reverse("tablero")).content.decode()

    datos = {"operario": usuarios["op_prod"].pk, "volver": "tablero"}
    respuesta = lider.post(reverse("orden_asignar", args=[orden.codigo]), datos, follow=True)
    assert respuesta.redirect_chain[-1][0] == reverse("tablero")
    assert "Por asignar" not in respuesta.content.decode()
    html = terminar_etapa(op_prod, orden)
    assert f"{orden.codigo}: etapa terminada. Sigue con: Embalaje." in html
    assert "Confirmar: terminé Embalaje" in html
    assert "Asignada a op_prod" in lider.get(reverse("tablero")).content.decode()
    assert "op_prod termina Embalaje." in lider.get(orden.get_absolute_url()).content.decode()
    html = terminar_etapa(op_prod, orden)
    assert f"{orden.codigo}: etapa terminada. Ahora: Trabajo terminado." in html
    assert "No tiene trabajos para avanzar" in html

    orden.refresh_from_db()
    assert orden.estado == Orden.Estado.TERMINADA and orden.asignado_a is None
    asignaciones = orden.eventos.filter(accion=Evento.Accion.ASIGNADA)
    assert list(asignaciones.values_list("usuario__username", flat=True)) == ["lider"]
