import hashlib
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from produccion import services
from produccion.models import MAX_BYTES_DISENO, Area, Etapa, Evento, Orden, TipoTrabajo, VersionDiseno

from .conftest import PNG, archivo_png

Estado = Orden.Estado
Accion = Evento.Accion
EstadoDiseno = VersionDiseno.Estado


def test_cp05_crear_orden_genera_codigo_estado_y_evento(orden, usuarios):
    assert orden.codigo == f"OT-{orden.pk:04d}"
    assert orden.estado == Estado.ESPERANDO_DISENO
    assert orden.ficha == {"Tallas": "S 10, M 40"}
    assert orden.siguiente_paso == "Diseño sube el diseño."
    evento = orden.eventos.get()
    assert (evento.accion, evento.usuario) == (Accion.CREADA, usuarios["ventas"])


def test_cp11_ok_del_cliente_pasa_la_orden_a_la_primera_etapa(orden_en_produccion, usuarios, tipo):
    orden = orden_en_produccion
    assert orden.estado == Estado.EN_PRODUCCION
    assert orden.etapa_actual == tipo.etapas.first()
    assert orden.asignado_a == usuarios["op_subli"]
    assert orden.siguiente_paso == "op_subli termina Sublimado."
    acciones = list(orden.eventos.values_list("accion", flat=True))
    assert acciones[-3:] == [Accion.DISENO_SUBIDO, Accion.DISENO_ACEPTADO, Accion.A_PRODUCCION]
    assert orden.eventos.last().detalle["Asignada a"] == "op_subli (única persona del área)"


def test_cp12_sin_ok_del_cliente_no_pasa_a_produccion(orden, usuarios):
    with pytest.raises(ValidationError):
        services.respuesta_cliente(orden, usuarios["ventas"], True)
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    for nombre in ("lider", "diseno", "op_prod"):
        with pytest.raises(PermissionDenied):
            services.respuesta_cliente(orden, usuarios[nombre], True)
    orden.refresh_from_db()
    assert orden.estado == Estado.ESPERANDO_DISENO
    assert orden.siguiente_paso == "Ventas registra la respuesta del cliente."


def test_el_ok_no_se_registra_dos_veces(orden_en_produccion, usuarios):
    with pytest.raises(ValidationError):
        services.respuesta_cliente(orden_en_produccion, usuarios["ventas"], True)


def test_cp13_terminar_etapa_pasa_a_la_siguiente(orden_en_costura, usuarios):
    assert orden_en_costura.siguiente_paso == "op_prod termina Costura."
    origen = orden_en_costura.etapa_actual
    services.avanzar(orden_en_costura, usuarios["op_prod"], origen.id)
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.etapa_actual.nombre == "Embalaje"
    evento = orden_en_costura.eventos.last()
    assert (evento.accion, evento.usuario, evento.etapa_origen) == (Accion.AVANZADA, usuarios["op_prod"], origen)


def test_misma_area_mantiene_al_operario(orden_en_costura, usuarios):
    orden = services.cambiar_prioridad(orden_en_costura, usuarios["lider"], True)
    services.avanzar(orden, usuarios["op_prod"], orden.etapa_actual_id)
    orden.refresh_from_db()
    assert (orden.etapa_actual.nombre, orden.asignado_a, orden.prioritaria) == ("Embalaje", usuarios["op_prod"], True)
    assert orden.siguiente_paso == "op_prod termina Embalaje."
    assert orden.eventos.last().detalle == {"Asignada a": "op_prod → op_prod"}


def test_otra_area_queda_sin_asignar(orden_en_produccion, usuarios):
    orden = services.asignar(orden_en_produccion, usuarios["lider"], usuarios["op_subli"].pk)
    services.avanzar(orden, usuarios["op_subli"], orden.etapa_actual_id)
    orden.refresh_from_db()
    assert (orden.etapa_actual.nombre, orden.asignado_a) == ("Costura", None)
    assert orden.siguiente_paso == "La líder de producción asigna Costura a un operario de Producción."
    assert orden.eventos.last().detalle == {"Asignada a": "op_subli → —"}


def test_operario_desactivado_pasa_a_la_unica_persona_del_area(orden_en_costura, usuarios):
    usuarios["op_prod"].is_active = False
    usuarios["op_prod"].save()
    services.avanzar(orden_en_costura, usuarios["lider"], orden_en_costura.etapa_actual_id)
    orden_en_costura.refresh_from_db()
    assert (orden_en_costura.etapa_actual.nombre, orden_en_costura.asignado_a) == ("Embalaje", usuarios["op_prod2"])
    detalle = {"Asignada a": "op_prod → op_prod2 (única persona del área)"}
    assert orden_en_costura.eventos.last().detalle == detalle


def test_area_sin_operarios_queda_sin_asignar(orden, usuarios, aceptar_diseno):
    usuarios["op_subli"].is_active = False
    usuarios["op_subli"].save()
    orden = aceptar_diseno(orden)
    assert orden.asignado_a is None
    assert orden.siguiente_paso == "La líder de producción asigna Sublimado a un operario de Sublimación."


def test_si_termina_la_lider_se_aplica_la_misma_regla(orden_en_costura, usuarios):
    services.avanzar(orden_en_costura, usuarios["lider"], orden_en_costura.etapa_actual_id)
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.asignado_a == usuarios["op_prod"]
    evento = orden_en_costura.eventos.last()
    assert (evento.usuario, evento.detalle) == (usuarios["lider"], {"Asignada a": "op_prod → op_prod"})


def test_ultima_etapa_termina_la_orden_y_la_deja_sin_asignar(orden_en_costura, usuarios):
    orden = orden_en_costura
    services.avanzar(orden, usuarios["op_prod"], orden.etapa_actual_id)
    orden.refresh_from_db()
    services.avanzar(orden, usuarios["op_prod"], orden.etapa_actual_id)
    orden.refresh_from_db()
    assert orden.estado == Estado.TERMINADA
    assert orden.etapa_actual is None and orden.asignado_a is None
    assert orden.eventos.last().detalle == {"Asignada a": "op_prod → —"}


def test_operario_pide_cambio_y_sigue_asignado(orden_en_costura, usuarios):
    services.pedir_cambio(orden_en_costura, usuarios["op_prod"], "Sigue Pedro, yo salgo a las 14:00")
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.motivo_cambio == "Sigue Pedro, yo salgo a las 14:00"
    assert orden_en_costura.asignado_a == usuarios["op_prod"]
    evento = orden_en_costura.eventos.last()
    assert (evento.accion, evento.usuario) == (Accion.CAMBIO_PEDIDO, usuarios["op_prod"])
    assert evento.detalle == {"Motivo": "Sigue Pedro, yo salgo a las 14:00"}


def test_pedir_cambio_exige_motivo_y_ser_el_asignado(orden_en_costura, usuarios):
    with pytest.raises(ValidationError):
        services.pedir_cambio(orden_en_costura, usuarios["op_prod"], "   ")
    with pytest.raises(ValidationError):
        services.pedir_cambio(orden_en_costura, usuarios["op_prod2"], "No es mío")
    for nombre in ("lider", "ventas"):
        with pytest.raises(PermissionDenied):
            services.pedir_cambio(orden_en_costura, usuarios[nombre], "Cambio")
    services.pedir_cambio(orden_en_costura, usuarios["op_prod"], "Cambio")
    with pytest.raises(ValidationError):
        services.pedir_cambio(orden_en_costura, usuarios["op_prod"], "Otra vez")


def test_reasignar_responde_el_pedido(orden_en_costura, usuarios):
    services.pedir_cambio(orden_en_costura, usuarios["op_prod"], "Sigue Pedro")
    services.asignar(orden_en_costura, usuarios["lider"], usuarios["op_prod2"].pk)
    orden_en_costura.refresh_from_db()
    assert (orden_en_costura.asignado_a, orden_en_costura.motivo_cambio) == (usuarios["op_prod2"], "")


def test_pedido_de_cambio_se_limpia_al_pasar_de_etapa(orden_en_costura, usuarios):
    orden = orden_en_costura
    services.pedir_cambio(orden, usuarios["op_prod"], "Sigue Pedro")
    services.avanzar(orden, usuarios["op_prod"], orden.etapa_actual_id)
    orden.refresh_from_db()
    assert (orden.asignado_a, orden.motivo_cambio) == (usuarios["op_prod"], "")
    services.avanzar(orden, usuarios["op_prod"], orden.etapa_actual_id)
    orden.refresh_from_db()
    assert (orden.estado, orden.asignado_a, orden.motivo_cambio) == (Estado.TERMINADA, None, "")


def test_operario_solo_termina_lo_asignado(orden_en_costura, usuarios):
    with pytest.raises(ValidationError):
        services.avanzar(orden_en_costura, usuarios["op_prod2"], orden_en_costura.etapa_actual_id)


def test_cp14_ultima_etapa_deja_la_orden_terminada(orden_en_costura, usuarios):
    services.avanzar(orden_en_costura, usuarios["op_prod"], orden_en_costura.etapa_actual_id)
    services.asignar(orden_en_costura, usuarios["lider"], usuarios["op_prod2"].pk)
    orden_en_costura.refresh_from_db()
    services.avanzar(orden_en_costura, usuarios["op_prod2"], orden_en_costura.etapa_actual_id)
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.estado == Estado.TERMINADA and orden_en_costura.etapa_actual is None
    assert orden_en_costura.eventos.last().accion == Accion.TERMINADA
    assert orden_en_costura.siguiente_paso == "Trabajo terminado."


def test_cp15_operario_de_otra_area_no_avanza(orden_en_costura, usuarios):
    with pytest.raises(PermissionDenied):
        services.avanzar(orden_en_costura, usuarios["op_subli"], orden_en_costura.etapa_actual_id)


def test_cp16_doble_envio_no_salta_etapas(orden_en_costura, usuarios):
    etapa_vista = orden_en_costura.etapa_actual_id
    eventos_antes = orden_en_costura.eventos.count()
    services.avanzar(orden_en_costura, usuarios["op_prod"], etapa_vista)
    with pytest.raises(ValidationError):
        services.avanzar(orden_en_costura, usuarios["op_prod"], etapa_vista)
    orden_en_costura.refresh_from_db()
    assert orden_en_costura.etapa_actual.secuencia == 3
    assert orden_en_costura.asignado_a == usuarios["op_prod"]
    assert orden_en_costura.eventos.count() == eventos_antes + 1


def test_cp18_eventos_no_se_modifican_ni_eliminan(orden):
    evento = orden.eventos.get()
    with pytest.raises(PermissionError):
        evento.save()
    with pytest.raises(PermissionError):
        evento.delete()
    with pytest.raises(DatabaseError), transaction.atomic():
        Evento.objects.filter(pk=evento.pk).update(accion=Accion.AVANZADA)
    with pytest.raises(DatabaseError), transaction.atomic():
        Evento.objects.filter(pk=evento.pk).delete()
    with pytest.raises(DatabaseError, match="historial"), transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        cursor.execute("TRUNCATE produccion_evento CASCADE")
    assert orden.eventos.count() == 1


def test_cp19_ruta_configurada_se_respeta(usuarios, datos_orden, aceptar_diseno):
    grabado = Area.objects.create(nombre="Grabado")
    souvenir = TipoTrabajo.objects.create(nombre="Souvenir")
    Etapa.objects.create(tipo=souvenir, secuencia=1, nombre="Grabar", area=grabado)
    orden = aceptar_diseno(services.crear_orden(usuarios["ventas"], {**datos_orden, "tipo": souvenir}))
    assert orden.etapa_actual.area == grabado
    services.avanzar(orden, usuarios["admin"], orden.etapa_actual_id)
    orden.refresh_from_db()
    assert orden.estado == Estado.TERMINADA


def test_base_de_datos_impide_datos_incoherentes(orden):
    with pytest.raises(DatabaseError), transaction.atomic():
        Orden.objects.filter(pk=orden.pk).update(estado=Estado.EN_PRODUCCION)
    with pytest.raises(DatabaseError), transaction.atomic():
        Orden.objects.filter(pk=orden.pk).update(cantidad=0)
    with pytest.raises(DatabaseError), transaction.atomic():
        Orden.objects.filter(pk=orden.pk).update(estado="inventado")


def test_diseno_guarda_nombre_aleatorio_y_huella(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png("logo colegio.png"))
    version = orden.disenos.get()
    assert version.nombre_original == "logo colegio.png" and "logo" not in version.archivo.name
    assert Path(version.archivo.path).read_bytes() == PNG
    assert version.sha256 == hashlib.sha256(PNG).hexdigest()


def test_cambios_del_cliente_exigen_comentario_y_vuelven_a_diseno(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(ValidationError):
        services.respuesta_cliente(orden, usuarios["ventas"], False, "  ")
    services.respuesta_cliente(orden, usuarios["ventas"], False, "Cambiar color")
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    versiones = list(orden.disenos.values_list("numero", "estado"))
    assert versiones == [(1, EstadoDiseno.RECHAZADA), (2, EstadoDiseno.ESPERANDO)]


def test_una_sola_version_abierta_y_nada_en_produccion(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(ValidationError):
        services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    services.respuesta_cliente(orden, usuarios["ventas"], True)
    with pytest.raises(ValidationError):
        services.subir_diseno(orden, usuarios["diseno"], archivo_png())


def test_indice_unico_parcial_impide_dos_versiones_abiertas(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(DatabaseError), transaction.atomic():
        VersionDiseno.objects.create(orden=orden, numero=2, archivo="x.png", nombre_original="x.png",
                                     sha256="0", subida_por=usuarios["diseno"])


@pytest.mark.parametrize("archivo", [
    SimpleUploadedFile("virus.exe", b"MZ" + b"\x00" * 10),
    SimpleUploadedFile("grande.pdf", b"%PDF-" + b"\x00" * MAX_BYTES_DISENO),
    SimpleUploadedFile("falso.png", b"<html><script>alert(1)</script>"),
], ids=["exe", "mayor_10MB", "contenido_falso"])
def test_cp28_archivo_no_permitido_se_rechaza(orden, usuarios, archivo):
    with pytest.raises(ValidationError):
        services.subir_diseno(orden, usuarios["diseno"], archivo)
    assert not orden.disenos.exists()


def test_borde_archivo_de_10MB_exactos_se_acepta(orden, usuarios):
    archivo = SimpleUploadedFile("justo.pdf", b"%PDF-" + b"\x00" * (MAX_BYTES_DISENO - 5))
    services.subir_diseno(orden, usuarios["diseno"], archivo)
    assert orden.disenos.count() == 1


def test_cp26_sin_diseno_aceptado_no_se_asigna(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(ValidationError):
        services.asignar(orden, usuarios["lider"], usuarios["op_subli"].pk)


def test_cp27_detener_exige_motivo_y_reanudan_lider_administracion_o_ventas(orden_en_costura, usuarios):
    orden = orden_en_costura
    with pytest.raises(ValidationError):
        services.detener(orden, usuarios["op_prod"], "   ")
    services.detener(orden, usuarios["op_prod"], "Falta hilo")
    orden.refresh_from_db()
    assert orden.siguiente_paso == "La líder, Administración o Ventas revisan el motivo y reanudan el trabajo."
    with pytest.raises(ValidationError):
        services.avanzar(orden, usuarios["op_prod"], orden.etapa_actual_id)
    for nombre in ("op_prod", "op_subli", "diseno"):
        with pytest.raises(PermissionDenied):
            services.reanudar(orden, usuarios[nombre])
    services.reanudar(orden, usuarios["lider"])
    orden.refresh_from_db()
    assert not orden.detenida
    acciones = list(orden.eventos.values_list("accion", "usuario__username"))[-2:]
    assert acciones == [(Accion.DETENIDA, "op_prod"), (Accion.REANUDADA, "lider")]


def test_cp29_lider_marca_y_quita_la_prioridad(orden_en_costura, usuarios, datos_orden, aceptar_diseno):
    otra = aceptar_diseno(services.crear_orden(usuarios["ventas"], datos_orden))
    services.cambiar_prioridad(otra, usuarios["lider"], True)
    services.cambiar_prioridad(otra, usuarios["lider"], True)
    assert Orden.objects.filter(estado=Estado.EN_PRODUCCION).first() == otra
    services.cambiar_prioridad(otra, usuarios["lider"], False)
    assert Orden.objects.filter(estado=Estado.EN_PRODUCCION).first() == orden_en_costura
    cambios = otra.eventos.filter(accion=Accion.PRIORIDAD).values_list("detalle", flat=True)
    assert list(cambios) == [{"Prioritaria": "No → Sí"}, {"Prioritaria": "Sí → No"}]


def test_prioridad_la_cambia_la_lider_y_no_en_ordenes_terminadas(orden, usuarios):
    with pytest.raises(PermissionDenied):
        services.cambiar_prioridad(orden, usuarios["ventas"], True)
    assert services.cambiar_prioridad(orden, usuarios["lider"], True).prioritaria
    Orden.objects.filter(pk=orden.pk).update(estado=Estado.TERMINADA)
    with pytest.raises(ValidationError):
        services.cambiar_prioridad(orden, usuarios["lider"], False)


def test_lider_mantiene_al_operario_que_pidio_cambio(orden_en_costura, usuarios):
    with pytest.raises(ValidationError):
        services.mantener_asignacion(orden_en_costura, usuarios["lider"])
    services.pedir_cambio(orden_en_costura, usuarios["op_prod"], "Me duele la espalda")
    with pytest.raises(PermissionDenied):
        services.mantener_asignacion(orden_en_costura, usuarios["op_prod"])
    orden = services.mantener_asignacion(orden_en_costura, usuarios["lider"])
    assert (orden.asignado_a, orden.motivo_cambio) == (usuarios["op_prod"], "")
    evento = orden.eventos.last()
    assert (evento.accion, evento.detalle) == (
        Accion.CAMBIO_RECHAZADO, {"Motivo del pedido": "Me duele la espalda", "Sigue a cargo": "op_prod"},
    )


def test_asignar_solo_operarios_del_area_y_solo_la_lider(orden_en_costura, usuarios):
    for operario in (usuarios["op_subli"].pk, usuarios["diseno"].pk, "abc", None):
        with pytest.raises(ValidationError):
            services.asignar(orden_en_costura, usuarios["lider"], operario)
    for nombre in ("ventas", "op_prod"):
        with pytest.raises(PermissionDenied):
            services.asignar(orden_en_costura, usuarios[nombre], usuarios["op_prod2"].pk)


def test_cp33_editar_orden_registra_antes_y_despues(orden, usuarios, datos_orden):
    nuevos = {**datos_orden, "cantidad": 60, "ficha": {"Tallas": "M 60"}}
    services.editar_orden(orden, usuarios["ventas"], nuevos)
    orden.refresh_from_db()
    assert orden.cantidad == 60
    evento = orden.eventos.last()
    assert evento.accion == Accion.EDITADA
    assert evento.detalle == {"Cantidad": "50 → 60", "Ficha": "Tallas: S 10, M 40 → Tallas: M 60"}


def test_cp33_reglas_de_edicion(orden_en_produccion, usuarios, datos_orden):
    otro_tipo = TipoTrabajo.objects.create(nombre="Otro")
    with pytest.raises(ValidationError):
        services.editar_orden(orden_en_produccion, usuarios["lider"], {**datos_orden, "tipo": otro_tipo})
    with pytest.raises(PermissionDenied):
        services.editar_orden(orden_en_produccion, usuarios["op_prod"], datos_orden)
    sin_cambios = orden_en_produccion.eventos.count()
    services.editar_orden(orden_en_produccion, usuarios["lider"], datos_orden)
    assert orden_en_produccion.eventos.count() == sin_cambios


def test_cp33_orden_terminada_no_se_edita(orden_en_costura, usuarios, datos_orden):
    Orden.objects.filter(pk=orden_en_costura.pk).update(estado=Estado.TERMINADA, etapa_actual=None)
    with pytest.raises(ValidationError):
        services.editar_orden(orden_en_costura, usuarios["admin"], {**datos_orden, "cantidad": 1})


def test_borde_cantidad_minima_y_entrega_hoy(usuarios, datos_orden):
    en_el_limite = {**datos_orden, "cantidad": 1, "fecha_entrega": timezone.localdate()}
    orden = services.crear_orden(usuarios["ventas"], en_el_limite)
    assert orden.cantidad == 1 and not orden.atrasada
    orden.fecha_entrega -= timedelta(days=1)
    assert orden.atrasada
