"""Control y diseños: diseño y aceptación (HU05), detener y reanudar (HU04) y asignación (HU02; flujo R-05)."""
from pathlib import Path

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from produccion import services
from produccion.models import Evento, Orden, VersionDiseno
from produccion.views import _contexto_mi_area

from .conftest import PNG, archivo_png

Accion = Evento.Accion
EstadoDiseno = VersionDiseno.Estado


# --- HU05: diseño y aceptación del cliente ---

def test_flujo_diseno_subir_y_aceptacion_del_cliente(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png("logo colegio.png"))
    v = orden.disenos.get()
    assert (v.numero, v.estado, v.subida_por) == (1, EstadoDiseno.POR_VALIDAR, usuarios["diseno"])
    services.respuesta_cliente(orden, usuarios["ventas"], True, "Aprobado por correo")
    v.refresh_from_db()
    orden.refresh_from_db()
    assert v.estado == EstadoDiseno.ACEPTADA and v.comentario == "Aprobado por correo"
    assert orden.estado == Orden.Estado.EN_PRODUCCION  # pasa sola a producción (R-05)
    acciones = list(orden.eventos.values_list("accion", flat=True))
    assert acciones[-3:] == [Accion.DISENO_SUBIDO, Accion.DISENO_ACEPTADO, Accion.LIBERADA]


def test_archivo_con_nombre_aleatorio_y_huella_sha256(orden, usuarios):
    import hashlib

    services.subir_diseno(orden, usuarios["diseno"], archivo_png("logo colegio.png"))
    v = orden.disenos.get()
    assert v.nombre_original == "logo colegio.png"
    assert "logo" not in v.archivo.name and v.archivo.name.startswith("disenos/")
    assert Path(v.archivo.path).read_bytes() == PNG
    assert v.sha256 == hashlib.sha256(PNG).hexdigest()


def test_cp26_sin_diseno_aceptado_no_entra_a_produccion(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    orden.refresh_from_db()
    assert orden.estado == Orden.Estado.PENDIENTE_LIBERACION  # espera la respuesta del cliente
    with pytest.raises(ValidationError):
        services.asignar(orden, usuarios["lider"], usuarios["op_subli"].pk)


def test_cp26_respuesta_del_cliente_por_formulario(client, usuarios, orden):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    client.force_login(usuarios["ventas"])
    r = client.post(reverse("diseno_cliente", args=[orden.codigo]), {"decision": "aprobar"}, follow=True)
    assert "pasó a producción" in r.content.decode()
    orden.refresh_from_db()
    assert orden.estado == Orden.Estado.EN_PRODUCCION


def test_cambios_del_cliente_exigen_comentario_y_vuelven_a_diseno(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(ValidationError):
        services.respuesta_cliente(orden, usuarios["ventas"], False, "  ")
    services.respuesta_cliente(orden, usuarios["ventas"], False, "Cambiar color a azul")
    assert orden.disenos.get().estado == EstadoDiseno.RECHAZADA
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())  # versión 2
    assert list(orden.disenos.values_list("numero", "estado")) == [
        (1, EstadoDiseno.RECHAZADA), (2, EstadoDiseno.POR_VALIDAR)]
    orden.refresh_from_db()
    assert orden.estado == Orden.Estado.PENDIENTE_LIBERACION


def test_no_se_sube_otra_version_mientras_hay_una_abierta(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(ValidationError):
        services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    assert orden.disenos.count() == 1


def test_diseno_no_cambia_en_produccion(orden_con_diseno, usuarios):
    with pytest.raises(ValidationError):
        services.subir_diseno(orden_con_diseno, usuarios["diseno"], archivo_png())


@pytest.mark.parametrize("archivo", [
    SimpleUploadedFile("virus.exe", b"MZ" + b"\x00" * 10),
    SimpleUploadedFile("grande.pdf", b"%PDF-" + b"\x00" * (10 * 1024 * 1024)),
    SimpleUploadedFile("falso.png", b"<html><script>alert(1)</script>"),
], ids=["exe", "mayor_10MB", "contenido_no_coincide"])
def test_cp28_archivo_no_permitido_se_rechaza(orden, usuarios, archivo):
    with pytest.raises(ValidationError):
        services.subir_diseno(orden, usuarios["diseno"], archivo)
    assert not orden.disenos.exists()


def test_permisos_de_cada_paso_del_diseno(orden, usuarios):
    for quien in ("op_prod", "lider", "ventas"):
        with pytest.raises(PermissionDenied):
            services.subir_diseno(orden, usuarios[quien], archivo_png())
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    for quien in ("diseno", "lider"):
        with pytest.raises(PermissionDenied):
            services.respuesta_cliente(orden, usuarios[quien], True)


def test_diseno_por_formulario_y_descarga_solo_con_sesion(client, usuarios, orden):
    client.force_login(usuarios["diseno"])
    client.post(reverse("diseno_subir", args=[orden.codigo]), {"archivo": archivo_png()})
    v = orden.disenos.get()
    url = reverse("diseno_archivo", args=[v.pk])
    r = client.get(url)
    assert r.status_code == 200 and r["Content-Type"] == "image/png"
    assert b"".join(r.streaming_content) == PNG
    client.logout()
    assert client.get(url).status_code == 302  # al inicio de sesión


def test_diseno_aparece_en_la_ficha_del_operario(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["op_prod"])
    html = client.get(reverse("mi_area")).content.decode()
    assert "Versión 1 aceptada por el cliente" in html


def test_disenador_ve_ordenes_por_subir_y_las_que_esperan_al_cliente(client, usuarios, orden):
    client.force_login(usuarios["diseno"])
    assert orden.codigo in client.get(reverse("mi_area")).content.decode()
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    html = client.get(reverse("mi_area")).content.decode()
    assert "No hay órdenes esperando diseño" in html and orden.codigo in html  # ahora espera al cliente


# --- HU04: detener con motivo y reanudar ---

def test_cp27_detener_exige_motivo_y_solo_la_lider_reanuda(orden_en_proceso, usuarios):
    o = orden_en_proceso
    with pytest.raises(ValidationError):
        services.detener(o, usuarios["op_prod"], "   ")
    services.detener(o, usuarios["op_prod"], "Falta hilo azul marino")
    o.refresh_from_db()
    assert o.detenida and o.motivo_detencion == "Falta hilo azul marino"
    for quien in ("op_prod", "ventas", "admin"):  # solo la líder destraba lo detenido
        with pytest.raises(PermissionDenied):
            services.reanudar(o, usuarios[quien])
    services.reanudar(o, usuarios["lider"])
    o.refresh_from_db()
    assert not o.detenida
    ev = o.eventos.filter(accion__in=[Accion.DETENIDA, Accion.REANUDADA])
    assert [(e.accion, e.usuario.username) for e in ev] == [
        (Accion.DETENIDA, "op_prod"), (Accion.REANUDADA, "lider")]
    assert ev[0].detalle == {"motivo": "Falta hilo azul marino"}


def test_orden_detenida_no_avanza(orden_en_proceso, usuarios):
    services.detener(orden_en_proceso, usuarios["lider"], "Cliente pidió esperar")
    with pytest.raises(ValidationError, match="detenida"):
        services.avanzar(orden_en_proceso, usuarios["op_prod"], orden_en_proceso.etapa_actual_id)


def test_tablero_avisa_las_ordenes_detenidas(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["op_prod"])
    client.post(reverse("orden_detener", args=[orden_en_proceso.codigo]), {"motivo": "Máquina 2 en mantención"})
    client.force_login(usuarios["lider"])
    html = client.get(reverse("tablero_parcial")).content.decode()
    assert "Trabajos detenidos" in html and "Máquina 2 en mantención" in html


def test_detener_sin_motivo_por_formulario_muestra_error(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["op_prod"])
    r = client.post(reverse("orden_detener", args=[orden_en_proceso.codigo]), {"motivo": ""}, follow=True)
    assert "por qué detiene" in r.content.decode()
    orden_en_proceso.refresh_from_db()
    assert not orden_en_proceso.detenida


# --- HU02: la líder asigna cada etapa y marca la prioridad (R-05) ---

@pytest.fixture
def tres_en_costura(orden_en_proceso, usuarios, datos_orden, aceptar_diseno):
    """Tres órdenes en Costura: la primera asignada a op_prod y las otras dos sin asignar."""
    ordenes = [orden_en_proceso]
    for _ in range(2):
        o = aceptar_diseno(services.crear_orden(usuarios["ventas"], datos_orden))
        services.asignar(o, usuarios["lider"], usuarios["op_subli"].pk)
        o.refresh_from_db()
        services.avanzar(o, usuarios["op_subli"], o.etapa_actual_id)
        o.refresh_from_db()
        ordenes.append(o)
    return ordenes


def test_cp29_lider_asigna_y_la_prioritaria_queda_primera(tres_en_costura, usuarios):
    tercera = tres_en_costura[2]
    services.asignar(tercera, usuarios["lider"], usuarios["op_prod2"].pk, prioritaria=True)
    tercera.refresh_from_db()
    assert tercera.prioritaria and tercera.asignado_a == usuarios["op_prod2"]
    en_costura = Orden.objects.filter(estado=Orden.Estado.EN_PRODUCCION, etapa_actual__nombre="Costura")
    assert en_costura.first() == tercera
    assert _contexto_mi_area(usuarios["op_prod2"])["actual"] == tercera
    ev = tercera.eventos.filter(accion=Accion.ASIGNADA).last()
    assert ev.detalle["asignado"]["despues"] == str(usuarios["op_prod2"]) and ev.detalle["prioritaria"] is True


def test_operario_ve_su_trabajo_actual_y_el_siguiente_asignado(tres_en_costura, usuarios):
    primera, segunda, _ = tres_en_costura
    services.asignar(segunda, usuarios["lider"], usuarios["op_prod"].pk)
    contexto = _contexto_mi_area(usuarios["op_prod"])
    assert (contexto["actual"], contexto["siguiente"]) == (primera, segunda)
    assert contexto["sin_asignar"] == 1
    assert _contexto_mi_area(usuarios["op_prod2"])["actual"] is None  # nada asignado: no toma por su cuenta


def test_prioridad_se_mantiene_en_la_etapa_siguiente(tres_en_costura, usuarios):
    o = tres_en_costura[2]
    services.asignar(o, usuarios["lider"], usuarios["op_prod"].pk, prioritaria=True)
    o.refresh_from_db()
    services.avanzar(o, usuarios["op_prod"], o.etapa_actual_id)
    o.refresh_from_db()
    assert o.prioritaria and o.asignado_a is None  # la líder asigna Embalaje


def test_asignar_solo_a_operarios_del_area_y_solo_la_lider(orden_en_proceso, usuarios):
    for persona in (usuarios["op_subli"].pk, usuarios["diseno"].pk, "abc"):
        with pytest.raises(ValidationError):
            services.asignar(orden_en_proceso, usuarios["lider"], persona)
    for quien in ("ventas", "op_prod"):
        with pytest.raises(PermissionDenied):
            services.asignar(orden_en_proceso, usuarios[quien], usuarios["op_prod2"].pk)


def test_asignar_por_formulario(client, usuarios, orden_en_proceso):
    client.force_login(usuarios["lider"])
    html = client.get(orden_en_proceso.get_absolute_url()).content.decode()
    assert "Reasignar Costura a" in html and str(usuarios["op_prod2"]) in html
    client.post(reverse("orden_asignar", args=[orden_en_proceso.codigo]),
                {"persona": usuarios["op_prod2"].pk, "prioritaria": "1"})
    orden_en_proceso.refresh_from_db()
    assert orden_en_proceso.prioritaria and orden_en_proceso.asignado_a == usuarios["op_prod2"]


def test_bandeja_de_la_lider_y_de_ventas(client, usuarios, orden_con_diseno, datos_orden):
    otra = services.crear_orden(usuarios["ventas"], datos_orden)
    services.subir_diseno(otra, usuarios["diseno"], archivo_png())
    client.force_login(usuarios["lider"])
    html = client.get(reverse("tablero_parcial")).content.decode()
    assert "Asignar Sublimado a un operario" in html and orden_con_diseno.codigo in html
    client.force_login(usuarios["ventas"])
    html = client.get(reverse("tablero_parcial")).content.decode()
    assert "Registrar la respuesta del cliente" in html and otra.codigo in html


def test_seed_demo_carga_dos_areas_y_ordenes_con_diseno(db, monkeypatch):
    from django.core.management import call_command

    from cuentas.models import Usuario
    from produccion.models import Area

    monkeypatch.setenv("DEMO_PASSWORD", "Demo-Kotoduo-2026")
    call_command("seed_demo")
    assert list(Area.objects.values_list("nombre", flat=True)) == ["Producción", "Sublimación"]
    assert Usuario.objects.count() == 6
    en_produccion = Orden.objects.exclude(estado=Orden.Estado.PENDIENTE_LIBERACION)
    assert en_produccion.count() == 3
    assert all(o.diseno_actual.estado == EstadoDiseno.ACEPTADA for o in en_produccion)
    assert en_produccion.filter(asignado_a__isnull=True).count() == 1  # la líder la ve en su bandeja
    assert VersionDiseno.objects.filter(estado=EstadoDiseno.POR_VALIDAR).count() == 1


def test_mi_area_muestra_todos_los_trabajos_asignados(client, tres_en_costura, usuarios):
    primera, segunda, tercera = tres_en_costura
    for o in (segunda, tercera):
        services.asignar(o, usuarios["lider"], usuarios["op_prod"].pk)
    client.force_login(usuarios["op_prod"])
    html = client.get(reverse("mi_area")).content.decode()
    assert "3 asignados" in html and "Luego, en este orden" in html
    assert all(o.codigo in html for o in tres_en_costura)


def test_aviso_cuando_la_lider_cambia_el_trabajo_en_curso(client, tres_en_costura, usuarios):
    primera, _, tercera = tres_en_costura
    client.force_login(usuarios["op_prod"])
    url = reverse("mi_area_siguiente") + f"?actual={primera.pk}"
    assert "cambió tus asignaciones" not in client.get(url).content.decode()
    services.asignar(tercera, usuarios["lider"], usuarios["op_prod"].pk, prioritaria=True)  # pasa a ser la actual
    assert "cambió tus asignaciones" in client.get(url).content.decode()
