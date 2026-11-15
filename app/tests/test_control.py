"""Control y diseños: diseño y aceptación (HU05), detener y reanudar (HU04) y prioridad (HU02 CA2)."""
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

def test_flujo_diseno_subir_validar_aceptar(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png("logo colegio.png"))
    v = orden.disenos.get()
    assert (v.numero, v.estado, v.subida_por) == (1, EstadoDiseno.POR_VALIDAR, usuarios["diseno"])
    services.validar_diseno(orden, usuarios["coord"], True)
    services.respuesta_cliente(orden, usuarios["ventas"], True, "Aprobado por correo")
    v.refresh_from_db()
    assert v.estado == EstadoDiseno.ACEPTADA and v.comentario == "Aprobado por correo"
    acciones = list(orden.eventos.values_list("accion", flat=True))
    assert acciones[-3:] == [Accion.DISENO_SUBIDO, Accion.DISENO_VALIDADO, Accion.DISENO_ACEPTADO]


def test_archivo_con_nombre_aleatorio_y_huella_sha256(orden, usuarios):
    import hashlib

    services.subir_diseno(orden, usuarios["diseno"], archivo_png("logo colegio.png"))
    v = orden.disenos.get()
    assert v.nombre_original == "logo colegio.png"
    assert "logo" not in v.archivo.name and v.archivo.name.startswith("disenos/")
    assert Path(v.archivo.path).read_bytes() == PNG
    assert v.sha256 == hashlib.sha256(PNG).hexdigest()


def test_cp26_no_se_libera_sin_diseno_aceptado(orden, usuarios):
    with pytest.raises(ValidationError, match="diseño aceptado"):
        services.liberar(orden, usuarios["coord"])
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    services.validar_diseno(orden, usuarios["coord"], True)
    with pytest.raises(ValidationError, match="diseño aceptado"):  # validado, pero sin respuesta del cliente
        services.liberar(orden, usuarios["coord"])
    orden.refresh_from_db()
    assert orden.estado == Orden.Estado.PENDIENTE_LIBERACION


def test_cp26_liberar_por_formulario_muestra_el_motivo(client, usuarios, orden):
    client.force_login(usuarios["coord"])
    r = client.post(reverse("orden_liberar", args=[orden.codigo]), follow=True)
    assert "falta el diseño aceptado" in r.content.decode()


def test_rechazo_exige_comentario_y_vuelve_a_diseno(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(ValidationError):
        services.validar_diseno(orden, usuarios["coord"], False, "  ")
    services.validar_diseno(orden, usuarios["coord"], False, "Logo pixelado")
    assert orden.disenos.get().estado == EstadoDiseno.RECHAZADA
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())  # versión 2
    services.validar_diseno(orden, usuarios["coord"], True)
    services.respuesta_cliente(orden, usuarios["ventas"], False, "Cambiar color a azul")
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())  # versión 3
    assert list(orden.disenos.values_list("numero", "estado")) == [
        (1, EstadoDiseno.RECHAZADA), (2, EstadoDiseno.RECHAZADA), (3, EstadoDiseno.POR_VALIDAR)]


def test_no_se_sube_otra_version_mientras_hay_una_abierta(orden, usuarios):
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(ValidationError):
        services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    assert orden.disenos.count() == 1


def test_diseno_no_cambia_despues_de_liberar(orden_en_bordado, usuarios):
    with pytest.raises(ValidationError):
        services.subir_diseno(orden_en_bordado, usuarios["diseno"], archivo_png())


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
    with pytest.raises(PermissionDenied):
        services.subir_diseno(orden, usuarios["op_bordado"], archivo_png())
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    with pytest.raises(PermissionDenied):
        services.validar_diseno(orden, usuarios["ventas"], True)
    services.validar_diseno(orden, usuarios["coord"], True)
    with pytest.raises(PermissionDenied):
        services.respuesta_cliente(orden, usuarios["diseno"], True)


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


def test_diseno_aparece_en_la_ficha_del_operario(client, usuarios, orden_en_bordado):
    client.force_login(usuarios["op_bordado"])
    html = client.get(reverse("mi_area")).content.decode()
    assert "Versión 1 aceptada por el cliente" in html


def test_disenador_ve_ordenes_por_subir(client, usuarios, orden):
    client.force_login(usuarios["diseno"])
    assert orden.codigo in client.get(reverse("mi_area")).content.decode()
    services.subir_diseno(orden, usuarios["diseno"], archivo_png())
    assert "No hay órdenes esperando diseño" in client.get(reverse("mi_area")).content.decode()


# --- HU04: detener con motivo y reanudar ---

def test_cp27_detener_exige_motivo_y_solo_coordinacion_reanuda(orden_en_bordado, usuarios):
    o = orden_en_bordado
    with pytest.raises(ValidationError):
        services.detener(o, usuarios["op_bordado"], "   ")
    services.detener(o, usuarios["op_bordado"], "Falta hilo azul marino")
    o.refresh_from_db()
    assert o.detenida and o.motivo_detencion == "Falta hilo azul marino"
    with pytest.raises(PermissionDenied):
        services.reanudar(o, usuarios["op_bordado"])
    services.reanudar(o, usuarios["coord"])
    o.refresh_from_db()
    assert not o.detenida
    ev = o.eventos.filter(accion__in=[Accion.DETENIDA, Accion.REANUDADA])
    assert [(e.accion, e.usuario.username) for e in ev] == [
        (Accion.DETENIDA, "op_bordado"), (Accion.REANUDADA, "coord")]
    assert ev[0].detalle == {"motivo": "Falta hilo azul marino"}


def test_orden_detenida_no_se_toma_ni_avanza(orden_en_bordado, usuarios):
    services.detener(orden_en_bordado, usuarios["coord"], "Cliente pidió esperar")
    with pytest.raises(ValidationError, match="detenida"):
        services.tomar(orden_en_bordado, usuarios["op_bordado"])
    with pytest.raises(ValidationError, match="detenida"):
        services.avanzar(orden_en_bordado, usuarios["op_bordado"], orden_en_bordado.etapa_actual_id)


def test_tablero_avisa_las_ordenes_detenidas(client, usuarios, orden_en_bordado):
    client.force_login(usuarios["op_bordado"])
    client.post(reverse("orden_detener", args=[orden_en_bordado.codigo]), {"motivo": "Máquina 2 en mantención"})
    client.force_login(usuarios["coord"])
    html = client.get(reverse("tablero_parcial")).content.decode()
    assert "Trabajos detenidos" in html and "Máquina 2 en mantención" in html


def test_detener_sin_motivo_por_formulario_muestra_error(client, usuarios, orden_en_bordado):
    client.force_login(usuarios["op_bordado"])
    r = client.post(reverse("orden_detener", args=[orden_en_bordado.codigo]), {"motivo": ""}, follow=True)
    assert "por qué detiene" in r.content.decode()
    orden_en_bordado.refresh_from_db()
    assert not orden_en_bordado.detenida


# --- HU02 CA2: prioridad y asignación ---

@pytest.fixture
def tres_en_bordado(orden_en_bordado, usuarios, datos_orden, aceptar_diseno):
    ordenes = [orden_en_bordado]
    for _ in range(2):
        o = aceptar_diseno(services.crear_orden(usuarios["ventas"], datos_orden))
        services.liberar(o, usuarios["coord"])
        o.refresh_from_db()
        services.avanzar(o, usuarios["diseno"], o.etapa_actual_id)
        ordenes.append(o)
    return ordenes


def test_cp29_prioritaria_queda_primera_y_asignada(tres_en_bordado, usuarios):
    tercera = tres_en_bordado[2]
    services.priorizar(tercera, usuarios["coord"], usuarios["op_bordado2"].pk)
    tercera.refresh_from_db()
    assert tercera.prioritaria and tercera.asignado_a == usuarios["op_bordado2"]
    en_bordado = Orden.objects.filter(estado=Orden.Estado.EN_PRODUCCION, etapa_actual__nombre="Bordado")
    assert en_bordado.first() == tercera
    assert _contexto_mi_area(usuarios["op_bordado2"])["actual"] == tercera
    assert _contexto_mi_area(usuarios["op_bordado"])["siguiente"] == tres_en_bordado[0]
    ev = tercera.eventos.get(accion=Accion.PRIORIZADA)
    assert ev.detalle["asignado"]["despues"] == str(usuarios["op_bordado2"])


def test_prioridad_se_mantiene_en_el_area_siguiente(tres_en_bordado, usuarios):
    o = tres_en_bordado[2]
    services.priorizar(o, usuarios["coord"], usuarios["op_bordado"].pk)
    o.refresh_from_db()
    services.avanzar(o, usuarios["op_bordado"], o.etapa_actual_id)
    o.refresh_from_db()
    assert o.prioritaria and o.asignado_a is None
    assert _contexto_mi_area(usuarios["op_terminacion"])["siguiente"] == o


def test_priorizar_solo_a_personas_del_area_y_solo_coordinacion(orden_en_bordado, usuarios):
    with pytest.raises(ValidationError):
        services.priorizar(orden_en_bordado, usuarios["coord"], usuarios["op_terminacion"].pk)
    with pytest.raises(ValidationError):
        services.priorizar(orden_en_bordado, usuarios["coord"], "abc")
    with pytest.raises(PermissionDenied):
        services.priorizar(orden_en_bordado, usuarios["ventas"], usuarios["op_bordado"].pk)


def test_priorizar_por_formulario(client, usuarios, orden_en_bordado):
    client.force_login(usuarios["coord"])
    html = client.get(orden_en_bordado.get_absolute_url()).content.decode()
    assert "Marcar prioritaria y asignar a" in html and str(usuarios["op_bordado2"]) in html
    client.post(reverse("orden_priorizar", args=[orden_en_bordado.codigo]), {"persona": usuarios["op_bordado2"].pk})
    orden_en_bordado.refresh_from_db()
    assert orden_en_bordado.prioritaria and orden_en_bordado.asignado_a == usuarios["op_bordado2"]


def test_seed_demo_carga_ordenes_con_diseno(db, monkeypatch):
    from django.core.management import call_command

    monkeypatch.setenv("DEMO_PASSWORD", "Demo-Kotoduo-2026")
    call_command("seed_demo")
    liberadas = Orden.objects.exclude(estado=Orden.Estado.PENDIENTE_LIBERACION)
    assert liberadas.count() == 3
    assert all(o.diseno_actual.estado == EstadoDiseno.ACEPTADA for o in liberadas)
    assert VersionDiseno.objects.filter(estado=EstadoDiseno.POR_VALIDAR).count() == 1
