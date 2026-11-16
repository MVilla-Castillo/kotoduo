"""Servicios del flujo e integración con PostgreSQL (HU01, HU02, HU03, RF14, RNF08; flujo R-05)."""
import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, transaction

from produccion import services
from produccion.models import Area, EtapaPlantilla, Evento, Orden, TipoTrabajo
from .conftest import archivo_png

Estado = Orden.Estado
Accion = Evento.Accion


def test_cp05_crear_orden_genera_codigo_estado_y_evento(orden, usuarios):
    assert orden.codigo == f"OT-{orden.pk:04d}"
    assert orden.estado == Estado.PENDIENTE_LIBERACION
    assert orden.ficha == {"Tallas": "S 10, M 40"}
    ev = orden.eventos.get()
    assert (ev.accion, ev.usuario) == (Accion.CREADA, usuarios["ventas"])


def test_cp11_aceptacion_del_cliente_pone_la_orden_en_la_primera_etapa(orden_con_diseno, usuarios, tipo):
    """R-05: cuando Ventas registra el OK del cliente, la orden pasa sola a producción."""
    orden = orden_con_diseno
    assert orden.estado == Estado.EN_PRODUCCION
    assert orden.etapa_actual == tipo.primera_etapa()
    assert orden.asignado_a is None  # espera que la líder la asigne
    ev = orden.eventos.get(accion=Accion.LIBERADA)
    assert (ev.usuario, ev.etapa_destino) == (usuarios["ventas"], tipo.primera_etapa())


def test_cp12_sin_aceptacion_del_cliente_no_pasa_a_produccion(orden, usuarios):
    with pytest.raises(ValidationError):  # no hay diseño esperando respuesta
        services.respuesta_cliente(orden, usuarios["ventas"], True)
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    for quien in ("lider", "diseno", "op_prod"):
        with pytest.raises(PermissionDenied):
            services.respuesta_cliente(orden, usuarios[quien], True)
    orden.refresh_from_db()
    assert orden.estado == Estado.PENDIENTE_LIBERACION


def test_la_aceptacion_no_se_registra_dos_veces(orden_con_diseno, usuarios):
    with pytest.raises(ValidationError):
        services.respuesta_cliente(orden_con_diseno, usuarios["ventas"], True)


def test_cp13_terminar_etapa_asignada_pasa_a_la_siguiente(orden_en_proceso, usuarios, areas):
    op = usuarios["op_prod"]
    assert orden_en_proceso.asignado_a == op
    origen = orden_en_proceso.etapa_actual
    services.avanzar(orden_en_proceso, op, origen.id)
    orden_en_proceso.refresh_from_db()
    assert orden_en_proceso.etapa_actual.nombre == "Embalaje"
    assert orden_en_proceso.etapa_actual.area == areas["Producción"]
    assert orden_en_proceso.asignado_a is None  # la líder asigna la etapa siguiente
    ev = orden_en_proceso.eventos.filter(accion=Accion.AVANZADA).last()
    assert (ev.usuario, ev.etapa_origen, ev.etapa_destino) == (op, origen, orden_en_proceso.etapa_actual)
    assert ev.fecha is not None


def test_operario_solo_termina_lo_que_tiene_asignado(orden_en_proceso, usuarios):
    """R-05: el operario no toma tareas por su cuenta; solo termina lo que la líder le asignó."""
    with pytest.raises(ValidationError):  # asignada a op_prod
        services.avanzar(orden_en_proceso, usuarios["op_prod2"], orden_en_proceso.etapa_actual_id)
    services.avanzar(orden_en_proceso, usuarios["op_prod"], orden_en_proceso.etapa_actual_id)
    orden_en_proceso.refresh_from_db()
    with pytest.raises(ValidationError):  # Embalaje aún sin asignar
        services.avanzar(orden_en_proceso, usuarios["op_prod"], orden_en_proceso.etapa_actual_id)


def test_cp14_ultima_etapa_deja_la_orden_terminada(orden_en_proceso, usuarios):
    services.avanzar(orden_en_proceso, usuarios["op_prod"], orden_en_proceso.etapa_actual_id)
    orden_en_proceso.refresh_from_db()
    services.asignar(orden_en_proceso, usuarios["lider"], usuarios["op_prod2"].pk)
    orden_en_proceso.refresh_from_db()
    services.avanzar(orden_en_proceso, usuarios["op_prod2"], orden_en_proceso.etapa_actual_id)
    orden_en_proceso.refresh_from_db()
    assert orden_en_proceso.estado == Estado.TERMINADA
    assert orden_en_proceso.etapa_actual is None
    assert orden_en_proceso.eventos.filter(accion=Accion.TERMINADA).exists()


def test_cp15_operario_de_otra_area_no_avanza(orden_en_proceso, usuarios):
    etapa = orden_en_proceso.etapa_actual_id
    with pytest.raises(PermissionDenied):
        services.avanzar(orden_en_proceso, usuarios["op_subli"], etapa)
    orden_en_proceso.refresh_from_db()
    assert orden_en_proceso.etapa_actual_id == etapa


def test_cp16_doble_envio_no_salta_etapas(orden_en_proceso, usuarios):
    etapa_vista = orden_en_proceso.etapa_actual_id
    services.avanzar(orden_en_proceso, usuarios["op_prod"], etapa_vista)
    with pytest.raises(ValidationError):
        services.avanzar(orden_en_proceso, usuarios["op_prod"], etapa_vista)
    orden_en_proceso.refresh_from_db()
    assert orden_en_proceso.etapa_actual.secuencia == 3
    assert orden_en_proceso.eventos.filter(accion=Accion.AVANZADA, usuario=usuarios["op_prod"]).count() == 1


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
    assert o.etapa_actual.area == nueva
    services.avanzar(o, usuarios["admin"], o.etapa_actual_id)
    o.refresh_from_db()
    assert o.estado == Estado.TERMINADA


def test_base_de_datos_impide_etapa_incoherente(orden):
    with pytest.raises(DatabaseError), transaction.atomic():
        Orden.objects.filter(pk=orden.pk).update(estado=Estado.EN_PRODUCCION)  # sin etapa actual
