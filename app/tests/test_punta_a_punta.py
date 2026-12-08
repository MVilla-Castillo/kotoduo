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
    datos = {"etapa": orden.etapa_actual_id, "volver": "mi_area"}
    respuesta = operario.post(reverse("orden_avanzar", args=[orden.codigo]), datos, follow=True)
    return respuesta.content.decode()


def test_operario_termina_las_etapas_de_su_area_sin_la_lider(usuarios, tipo):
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
    diseno.post(reverse("diseno_subir", args=[orden.codigo]), {"archivo": archivo_png()})
    ventas.post(reverse("diseno_cliente", args=[orden.codigo]), {"decision": "aceptar"})
    lider.post(reverse("orden_asignar", args=[orden.codigo]), {"operario": usuarios["op_subli"].pk})

    html = terminar_etapa(op_subli, orden)
    assert f"{orden.codigo}: etapa terminada." in html and "Sigues con" not in html
    orden.refresh_from_db()
    assert (orden.etapa_actual.nombre, orden.asignado_a) == ("Costura", None)
    assert "Sin asignar" in lider.get(reverse("tablero")).content.decode()

    lider.post(reverse("orden_asignar", args=[orden.codigo]), {"operario": usuarios["op_prod"].pk})
    html = terminar_etapa(op_prod, orden)
    assert f"{orden.codigo}: etapa terminada. Sigues con: Embalaje." in html
    assert "Confirmar: terminé Embalaje" in html
    assert "Asignada a op_prod" in lider.get(reverse("tablero")).content.decode()
    assert "op_prod termina Embalaje." in lider.get(orden.get_absolute_url()).content.decode()
    html = terminar_etapa(op_prod, orden)
    assert f"{orden.codigo}: etapa terminada." in html and "No tienes trabajos asignados" in html

    orden.refresh_from_db()
    assert orden.estado == Orden.Estado.TERMINADA and orden.asignado_a is None
    asignaciones = orden.eventos.filter(accion=Evento.Accion.ASIGNADA)
    assert list(asignaciones.values_list("usuario__username", flat=True)) == ["lider", "lider"]
