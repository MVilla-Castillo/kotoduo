"""Pruebas críticas de edición de orden y ficha (HU01, T16, SEG-01, RF14)."""
from datetime import timedelta

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Rol, Usuario
from produccion import services
from produccion.models import Area, EtapaPlantilla, Evento, Orden, TipoTrabajo

from .conftest import CLAVE


def _payload(orden, **cambios):
    base = {
        "tipo": orden.tipo_id,
        "producto": orden.producto,
        "cantidad": orden.cantidad,
        "tecnica": orden.tecnica,
        "materiales": orden.materiales,
        "fecha_entrega": orden.fecha_entrega.isoformat(),
        "ficha_texto": "\n".join(f"{k}: {v}" for k, v in orden.ficha.items()),
    }
    base.update(cambios)
    return base


# --- Permisos (SEG-01): Ventas solo propias; Coord/Admin todas; resto 403 ---

def test_ventas_edita_su_propia_orden_y_registra_auditoria(client, usuarios, orden):
    client.force_login(usuarios["ventas"])
    url = reverse("orden_editar", args=[orden.codigo])
    assert client.get(url).status_code == 200

    r = client.post(url, _payload(orden, cantidad=80, ficha_texto="Tallas: M 40, L 40\nColor: Negro"))
    assert r.status_code == 302
    orden.refresh_from_db()
    assert orden.cantidad == 80
    assert orden.ficha == {"Tallas": "M 40, L 40", "Color": "Negro"}

    ev = orden.eventos.last()
    assert ev.accion == Evento.Accion.EDITADA
    assert ev.usuario == usuarios["ventas"]
    assert ev.detalle["cantidad"] == {"antes": 50, "despues": 80}
    assert "producto" not in ev.detalle
    assert any("Cantidad: 50 → 80" in p for p in ev.detalle_legible())


def test_ventas_no_puede_editar_orden_de_otro_vendedor(client, usuarios, orden):
    otro_ventas = Usuario.objects.create_user("ventas2", password=CLAVE, rol=Rol.VENTAS)
    with pytest.raises(PermissionDenied):
        services.editar_orden(orden, otro_ventas, {"cantidad": 99})

    client.force_login(otro_ventas)
    url = reverse("orden_editar", args=[orden.codigo])
    assert client.get(url).status_code == 403
    assert client.post(url, _payload(orden, cantidad=99)).status_code == 403
    orden.refresh_from_db()
    assert orden.cantidad == 50


@pytest.mark.parametrize("rol_key", ["coord", "admin"])
def test_coordinacion_y_admin_editan_orden_ajena(client, usuarios, orden, rol_key):
    client.force_login(usuarios[rol_key])
    r = client.post(reverse("orden_editar", args=[orden.codigo]), _payload(orden, producto="Polerón actualizado"))
    assert r.status_code == 302
    orden.refresh_from_db()
    assert orden.producto == "Polerón actualizado"


@pytest.mark.parametrize("rol_key", ["op_bordado", "diseno", "pantalla"])
def test_roles_sin_permiso_reciben_403_y_no_ven_boton(client, usuarios, orden, rol_key):
    client.force_login(usuarios[rol_key])
    url = reverse("orden_editar", args=[orden.codigo])
    assert client.get(url).status_code == 403
    assert client.post(url, _payload(orden, cantidad=99)).status_code == 403
    detalle = client.get(orden.get_absolute_url()).content.decode()
    assert url not in detalle
    orden.refresh_from_db()
    assert orden.cantidad == 50


# --- Integridad de estados y ruta de etapas ---

def test_no_se_puede_editar_orden_terminada(client, usuarios, orden_en_bordado):
    # Avanzar hasta terminada (Bordado -> Embalaje -> Terminada)
    o = orden_en_bordado
    services.avanzar(o, usuarios["op_bordado"], o.etapa_actual_id)
    o.refresh_from_db()
    services.avanzar(o, usuarios["op_terminacion"], o.etapa_actual_id)
    o.refresh_from_db()
    assert o.estado == Orden.Estado.TERMINADA

    with pytest.raises(ValidationError, match="terminada"):
        services.editar_orden(o, usuarios["admin"], {"cantidad": 99})

    client.force_login(usuarios["admin"])
    r = client.post(reverse("orden_editar", args=[o.codigo]), _payload(o, cantidad=99), follow=True)
    assert "No se puede editar una orden terminada" in r.content.decode()
    o.refresh_from_db()
    assert o.cantidad == 50


def test_no_se_cambia_tipo_en_produccion_pero_si_otros_campos(client, usuarios, areas, orden_en_bordado):
    otro_tipo = TipoTrabajo.objects.create(nombre="Sublimación")
    EtapaPlantilla.objects.create(tipo=otro_tipo, secuencia=1, nombre="Sublimar", area=areas["Bordado"])

    # Servicio bloquea cambio de tipo si ya está en producción
    with pytest.raises(ValidationError, match="tipo de trabajo"):
        services.editar_orden(orden_en_bordado, usuarios["coord"], {"tipo": otro_tipo})

    # En formulario HTTP el campo tipo viene deshabilitado; editar cantidad sí funciona
    client.force_login(usuarios["coord"])
    r = client.post(
        reverse("orden_editar", args=[orden_en_bordado.codigo]),
        _payload(orden_en_bordado, tipo=otro_tipo.pk, cantidad=65),
    )
    assert r.status_code == 302
    orden_en_bordado.refresh_from_db()
    assert orden_en_bordado.tipo_id != otro_tipo.pk
    assert orden_en_bordado.cantidad == 65


def test_si_permite_cambiar_tipo_antes_de_liberar(usuarios, areas, orden):
    otro_tipo = TipoTrabajo.objects.create(nombre="Señalética")
    EtapaPlantilla.objects.create(tipo=otro_tipo, secuencia=1, nombre="Corte", area=areas["Terminación"])

    services.editar_orden(orden, usuarios["ventas"], {"tipo": otro_tipo})
    orden.refresh_from_db()
    assert orden.tipo_id == otro_tipo.pk


# --- Validaciones de ficha, fecha de entrega, sin-cambios y XSS ---

def test_editar_con_ficha_invalida_no_guarda(client, usuarios, orden):
    client.force_login(usuarios["ventas"])
    r = client.post(reverse("orden_editar", args=[orden.codigo]), _payload(orden, ficha_texto="linea sin dos puntos"))
    assert r.status_code == 200
    assert "dato: valor" in r.content.decode()
    orden.refresh_from_db()
    assert orden.ficha == {"Tallas": "S 10, M 40"}


def test_orden_atrasada_permite_editar_otros_campos_pero_no_nueva_fecha_pasada(client, usuarios, orden_en_bordado):
    ayer = timezone.localdate() - timedelta(days=1)
    hace_una_semana = timezone.localdate() - timedelta(days=7)
    Orden.objects.filter(pk=orden_en_bordado.pk).update(fecha_entrega=ayer)
    orden_en_bordado.refresh_from_db()

    client.force_login(usuarios["coord"])
    # Mantener su fecha original (aunque sea pasada) al editar materiales funciona
    r = client.post(
        reverse("orden_editar", args=[orden_en_bordado.codigo]),
        _payload(orden_en_bordado, materiales="Algodón reforzado"),
    )
    assert r.status_code == 302
    orden_en_bordado.refresh_from_db()
    assert orden_en_bordado.materiales == "Algodón reforzado"

    # Cambiar a otra fecha pasada se rechaza
    r2 = client.post(
        reverse("orden_editar", args=[orden_en_bordado.codigo]),
        _payload(orden_en_bordado, fecha_entrega=hace_una_semana.isoformat()),
    )
    assert r2.status_code == 200
    assert "anterior a hoy" in r2.content.decode()


def test_editar_sin_cambios_no_crea_evento_vacio(usuarios, orden):
    antes = orden.eventos.count()
    services.editar_orden(orden, usuarios["ventas"], {"producto": orden.producto, "cantidad": orden.cantidad})
    assert orden.eventos.count() == antes


def test_editar_escapa_html_en_producto(client, usuarios, orden):
    client.force_login(usuarios["ventas"])
    r = client.post(
        reverse("orden_editar", args=[orden.codigo]),
        _payload(orden, producto="<script>alert(1)</script>"),
        follow=True,
    )
    html = r.content.decode()
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
