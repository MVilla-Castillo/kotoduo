"""Servicios del flujo e integración con PostgreSQL (HU01, HU02, HU03, RF14, RNF08)."""
import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, transaction

from produccion import services
from produccion.models import Area, EtapaPlantilla, Evento, Orden, TipoTrabajo

Estado = Orden.Estado
Accion = Evento.Accion


def test_cp05_crear_orden_genera_codigo_estado_y_evento(orden, usuarios):
    assert orden.codigo == f"OT-{orden.pk:04d}"
    assert orden.estado == Estado.PENDIENTE_LIBERACION
    assert orden.ficha == {"Tallas": "S 10, M 40"}
    ev = orden.eventos.get()
    assert (ev.accion, ev.usuario) == (Accion.CREADA, usuarios["ventas"])


def test_cp11_liberar_pone_la_orden_en_la_primera_etapa(orden_con_diseno, usuarios, tipo):
    orden = orden_con_diseno
    services.liberar(orden, usuarios["coord"])
    orden.refresh_from_db()
    assert orden.estado == Estado.EN_PRODUCCION
    assert orden.etapa_actual == tipo.primera_etapa()
    assert orden.eventos.filter(accion=Accion.LIBERADA, etapa_destino=tipo.primera_etapa()).exists()


def test_cp12_ventas_no_puede_liberar(orden, usuarios):
    with pytest.raises(PermissionDenied):
        services.liberar(orden, usuarios["ventas"])
    orden.refresh_from_db()
    assert orden.estado == Estado.PENDIENTE_LIBERACION


def test_no_se_libera_dos_veces(orden_con_diseno, usuarios):
    orden = orden_con_diseno
    services.liberar(orden, usuarios["coord"])
    with pytest.raises(ValidationError):
        services.liberar(orden, usuarios["coord"])


def test_cp13_tomar_y_terminar_etapa_pasa_al_area_siguiente(orden_en_bordado, usuarios, areas):
    op = usuarios["op_bordado"]
    services.tomar(orden_en_bordado, op)
    orden_en_bordado.refresh_from_db()
    assert orden_en_bordado.asignado_a == op
    origen = orden_en_bordado.etapa_actual
    services.avanzar(orden_en_bordado, op, origen.id)
    orden_en_bordado.refresh_from_db()
    assert orden_en_bordado.etapa_actual.area == areas["Terminación"]
    assert orden_en_bordado.asignado_a is None
    ev = orden_en_bordado.eventos.filter(accion=Accion.AVANZADA).last()
    assert (ev.usuario, ev.etapa_origen, ev.etapa_destino) == (op, origen, orden_en_bordado.etapa_actual)
    assert ev.fecha is not None


def test_otro_operario_no_toma_una_tarea_ya_tomada(orden_en_bordado, usuarios):
    services.tomar(orden_en_bordado, usuarios["op_bordado"])
    with pytest.raises(ValidationError):
        services.tomar(orden_en_bordado, usuarios["op_bordado2"])
    with pytest.raises(ValidationError):
        services.avanzar(orden_en_bordado, usuarios["op_bordado2"], orden_en_bordado.etapa_actual_id)


def test_cp14_ultima_etapa_deja_la_orden_terminada(orden_en_bordado, usuarios):
    services.avanzar(orden_en_bordado, usuarios["op_bordado"], orden_en_bordado.etapa_actual_id)
    orden_en_bordado.refresh_from_db()
    services.avanzar(orden_en_bordado, usuarios["op_terminacion"], orden_en_bordado.etapa_actual_id)
    orden_en_bordado.refresh_from_db()
    assert orden_en_bordado.estado == Estado.TERMINADA
    assert orden_en_bordado.etapa_actual is None
    assert orden_en_bordado.eventos.filter(accion=Accion.TERMINADA).exists()


def test_cp15_operario_de_otra_area_no_avanza(orden_en_bordado, usuarios):
    etapa = orden_en_bordado.etapa_actual_id
    with pytest.raises(PermissionDenied):
        services.avanzar(orden_en_bordado, usuarios["op_terminacion"], etapa)
    orden_en_bordado.refresh_from_db()
    assert orden_en_bordado.etapa_actual_id == etapa


def test_cp16_doble_envio_no_salta_etapas(orden_en_bordado, usuarios):
    etapa_vista = orden_en_bordado.etapa_actual_id
    services.avanzar(orden_en_bordado, usuarios["op_bordado"], etapa_vista)
    with pytest.raises(ValidationError):
        services.avanzar(orden_en_bordado, usuarios["op_bordado"], etapa_vista)
    orden_en_bordado.refresh_from_db()
    assert orden_en_bordado.etapa_actual.secuencia == 3
    assert orden_en_bordado.eventos.filter(accion=Accion.AVANZADA, usuario=usuarios["op_bordado"]).count() == 1


def test_cp18_eventos_no_se_modifican_ni_eliminan(orden):
    ev = orden.eventos.get()
    with pytest.raises(PermissionError):
        ev.save()
    with pytest.raises(PermissionError):
        ev.delete()
    for intento in (lambda: Evento.objects.filter(pk=ev.pk).update(accion="avanzada"),
                    lambda: Evento.objects.filter(pk=ev.pk).delete()):
        with pytest.raises(DatabaseError), transaction.atomic():
            intento()  # trigger de PostgreSQL
    assert Evento.objects.get(pk=ev.pk).accion == Accion.CREADA


def test_cp19_ruta_configurada_en_administracion_se_respeta(usuarios, datos_orden, aceptar_diseno):
    nueva = Area.objects.create(nombre="Grabado")
    tipo = TipoTrabajo.objects.create(nombre="Souvenir")
    EtapaPlantilla.objects.create(tipo=tipo, secuencia=1, nombre="Grabar", area=nueva)
    o = aceptar_diseno(services.crear_orden(usuarios["ventas"], {**datos_orden, "tipo": tipo}))
    services.liberar(o, usuarios["coord"])
    o.refresh_from_db()
    assert o.etapa_actual.area == nueva
    services.avanzar(o, usuarios["admin"], o.etapa_actual_id)
    o.refresh_from_db()
    assert o.estado == Estado.TERMINADA


def test_base_de_datos_impide_etapa_incoherente(orden):
    with pytest.raises(DatabaseError), transaction.atomic():
        Orden.objects.filter(pk=orden.pk).update(estado=Estado.EN_PRODUCCION)  # sin etapa actual
