from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from cuentas import permisos
from cuentas.models import ROLES_CON_AREA, Rol

from . import services
from .forms import OrdenForm
from .models import Area, EtapaPlantilla, Orden, VersionDiseno

Estado = Orden.Estado


def _con_siguiente(ordenes):
    """Anota orden.sigue (etapa siguiente) con una sola consulta de etapas."""
    ordenes = list(ordenes)
    tipos = {o.tipo_id for o in ordenes}
    rutas = {}
    for etapa in EtapaPlantilla.objects.filter(tipo_id__in=tipos).select_related("area").order_by("tipo_id", "secuencia"):
        rutas.setdefault(etapa.tipo_id, []).append(etapa)
    for o in ordenes:
        ruta = rutas.get(o.tipo_id, [])
        ids = [e.id for e in ruta]
        i = ids.index(o.etapa_actual_id) if o.etapa_actual_id in ids else None
        o.sigue = ruta[i + 1] if i is not None and i + 1 < len(ruta) else None
    return ordenes


def login_parcial(vista):
    """Para parciales HTMX: si la sesión expiró, redirige la página completa al login."""

    def envoltura(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return HttpResponse(status=204, headers={"HX-Redirect": reverse("login")})
        return vista(request, *args, **kwargs)

    return envoltura


def _volver(request, defecto):
    destino = request.POST.get("next")
    if destino and url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
        return redirect(destino)
    return redirect(defecto)


@login_required
def inicio(request):
    return redirect("mi_area" if request.user.rol in ROLES_CON_AREA else "tablero")


# Qué respuesta espera cada orden pendiente según el estado de su diseño.
RESPUESTAS = [
    (permisos.VALIDAR_DISENO, VersionDiseno.Estado.POR_VALIDAR, "Validar el diseño"),
    (permisos.ACEPTAR_DISENO, VersionDiseno.Estado.VALIDADA, "Registrar la respuesta del cliente"),
    (permisos.LIBERAR, VersionDiseno.Estado.ACEPTADA, "Liberar a producción"),
]


def _por_responder(usuario, pendientes):
    """Órdenes pendientes que esperan una acción de este usuario (bandeja del tablero)."""
    lista = []
    for o in pendientes:
        diseno = o.diseno_actual
        for accion, estado, texto in RESPUESTAS:
            if diseno and diseno.estado == estado and permisos.puede(usuario, accion, o):
                lista.append((o, texto))
    return lista


def _contexto_tablero(usuario):
    en_produccion = _con_siguiente(
        Orden.objects.filter(estado=Estado.EN_PRODUCCION).select_related("tipo", "etapa_actual__area", "asignado_a")
    )
    columnas = [(area, [o for o in en_produccion if o.etapa_actual.area_id == area.id])
                for area in Area.objects.filter(activa=True)]
    pendientes = list(
        Orden.objects.filter(estado=Estado.PENDIENTE_LIBERACION).select_related("tipo").prefetch_related("disenos")
    )
    terminadas = list(Orden.objects.filter(estado=Estado.TERMINADA).select_related("tipo").order_by("-actualizada_en")[:10])
    # Las columnas sin trabajos se juntan en una sola al final, salvo la del área propia (R-11).
    vacias = (["Pendientes de liberación"] if not pendientes else []) \
        + [str(area) for area, ordenes in columnas if not ordenes and area.id != usuario.area_id] \
        + (["Terminadas recientes"] if not terminadas else [])
    return {
        "detenidas": [o for o in en_produccion if o.detenida],  # aviso en el tablero (RF12, C8)
        "por_responder": _por_responder(usuario, pendientes),
        "columnas": [(area, ordenes) for area, ordenes in columnas if ordenes or area.id == usuario.area_id],
        "pendientes": pendientes,
        "terminadas": terminadas,
        "vacias": vacias,
    }


@login_required
@permisos.requiere_permiso(permisos.VER_TABLERO)
def tablero(request):
    return render(request, "produccion/tablero.html", _contexto_tablero(request.user))


@login_parcial
@permisos.requiere_permiso(permisos.VER_TABLERO)
def tablero_parcial(request):
    # Solo se reemplazan las columnas (y los avisos fuera de banda): el contenedor
    # del tablero no se recrea y conserva su desplazamiento horizontal.
    return render(request, "produccion/_tablero.html", _contexto_tablero(request.user))


def _contexto_mi_area(usuario):
    cola = _con_siguiente(
        Orden.objects.filter(estado=Estado.EN_PRODUCCION, etapa_actual__area_id=usuario.area_id)
        .select_related("tipo", "etapa_actual__area", "asignado_a").prefetch_related("disenos")
    )
    en_curso = [o for o in cola if o.asignado_a_id == usuario.pk]
    disponibles = [o for o in cola if o.asignado_a_id is None and not o.detenida]
    return {
        "actual": en_curso[0] if en_curso else None,
        "tambien_mias": en_curso[1:],
        "siguiente": disponibles[0] if disponibles else None,
        "en_cola": len(disponibles),
        "tomadas_por_otros": sum(1 for o in cola if o.asignado_a_id not in (None, usuario.pk)),
    }


@login_required
def mi_area(request):
    if request.user.rol not in ROLES_CON_AREA or request.user.area_id is None:
        return redirect("tablero")
    contexto = _contexto_mi_area(request.user)
    if request.user.rol == Rol.DISENO:
        # Órdenes sin diseño en curso: nunca tuvieron versión o la última fue rechazada.
        contexto["disenos_por_subir"] = (
            Orden.objects.filter(estado=Estado.PENDIENTE_LIBERACION)
            .exclude(disenos__estado__in=VersionDiseno.ABIERTAS).prefetch_related("disenos")
        )
    return render(request, "produccion/mi_area.html", contexto)


@login_parcial
def mi_area_siguiente(request):
    if request.user.rol not in ROLES_CON_AREA or request.user.area_id is None:
        return redirect("tablero")
    return render(request, "produccion/_mi_area_siguiente.html", _contexto_mi_area(request.user))


@login_required
@permisos.requiere_permiso(permisos.CREAR_ORDEN)
def orden_nueva(request):
    form = OrdenForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        orden = services.crear_orden(request.user, form.datos())
        messages.success(request, f"Orden {orden.codigo} registrada. Queda pendiente de liberación.")
        return redirect(orden)
    return render(request, "produccion/orden_nueva.html", {"form": form})


@login_required
def orden_editar(request, codigo):
    orden = get_object_or_404(Orden, codigo=codigo)
    permisos.exigir(request.user, permisos.EDITAR_ORDEN, orden)
    if orden.estado == Estado.TERMINADA:
        messages.error(request, "No se puede editar una orden terminada.")
        return redirect(orden)
    form = OrdenForm(request.POST or None, instance=orden)
    if request.method == "POST" and form.is_valid():
        try:
            services.editar_orden(orden, request.user, form.datos())
        except ValidationError as e:
            messages.error(request, e.messages[0])
        else:
            messages.success(request, f"Orden {orden.codigo} actualizada.")
            return redirect(orden)
    return render(request, "produccion/orden_nueva.html", {"form": form, "orden": orden})


@login_required
@permisos.requiere_permiso(permisos.VER_TABLERO)
def orden_detalle(request, codigo):
    orden = get_object_or_404(
        Orden.objects.select_related("tipo", "etapa_actual__area", "asignado_a", "creada_por")
        .prefetch_related("disenos__subida_por"), codigo=codigo)
    ruta = list(orden.tipo.etapas.select_related("area"))
    actual = next((e for e in ruta if e.id == orden.etapa_actual_id), None)
    for e in ruta:
        if orden.estado == Estado.TERMINADA or (actual and e.secuencia < actual.secuencia):
            e.marca = "hecha"
        elif actual and e.id == actual.id:
            e.marca = "actual"
        else:
            e.marca = "pendiente"
    eventos = None
    if permisos.puede(request.user, permisos.ADMINISTRAR):
        eventos = orden.eventos.select_related("usuario", "etapa_origen", "etapa_destino")
    personas = None
    if orden.estado == Estado.EN_PRODUCCION and permisos.puede(request.user, permisos.PRIORIZAR, orden):
        personas = services.personas_del_area(orden.etapa_actual.area_id)
    versiones = list(orden.disenos.all())
    diseno = versiones[-1] if versiones else None
    # "Terminar etapa" es la acción principal solo para quien hace el trabajo; para el resto es secundaria (R-10).
    terminar_es_mio = orden.asignado_a_id == request.user.id or (
        not orden.asignado_a_id and orden.etapa_actual_id and request.user.area_id == orden.etapa_actual.area_id)
    return render(request, "produccion/orden_detalle.html", {
        "orden": orden, "ruta": ruta, "eventos": eventos, "personas": personas, "terminar_es_mio": terminar_es_mio,
        "versiones": versiones, "diseno": diseno,
        "puede_subir_nueva": diseno is None or diseno.estado == VersionDiseno.Estado.RECHAZADA,
        "puede_ver_disenos": permisos.puede(request.user, permisos.VER_DISENO, orden),
    })


def _accion(request, codigo, funcion, *args):
    orden = get_object_or_404(Orden, codigo=codigo)
    try:
        orden = funcion(orden, request.user, *args)
    except ValidationError as e:
        messages.error(request, e.messages[0])
        return None, orden
    return True, orden


@require_POST
@login_required
def orden_liberar(request, codigo):
    ok, orden = _accion(request, codigo, services.liberar)
    if ok:
        messages.success(request, f"{orden.codigo} liberada: está en la cola de {orden.etapa_actual.area}.")
    return _volver(request, orden)


@require_POST
@login_required
def orden_tomar(request, codigo):
    ok, orden = _accion(request, codigo, services.tomar)
    if ok:
        messages.success(request, f"Tomaste {orden.codigo}: {orden.etapa_actual.nombre}.")
    return _volver(request, orden)


@require_POST
@login_required
def orden_avanzar(request, codigo):
    ok, orden = _accion(request, codigo, services.avanzar, request.POST.get("etapa_esperada"))
    if ok:
        if orden.estado == Estado.TERMINADA:
            messages.success(request, f"{orden.codigo} terminada.")
        else:
            messages.success(request, f"{orden.codigo} pasó a {orden.etapa_actual.nombre} ({orden.etapa_actual.area}).")
    return _volver(request, orden)


@require_POST
@login_required
def orden_priorizar(request, codigo):
    ok, orden = _accion(request, codigo, services.priorizar, request.POST.get("persona"))
    if ok:
        messages.success(request, f"{orden.codigo} es prioritaria y quedó asignada a {orden.asignado_a}.")
    return _volver(request, orden)


@require_POST
@login_required
def orden_detener(request, codigo):
    ok, orden = _accion(request, codigo, services.detener, request.POST.get("motivo"))
    if ok:
        messages.success(request, f"{orden.codigo} detenida. Coordinación ve el aviso en el tablero.")
    return _volver(request, orden)


@require_POST
@login_required
def orden_reanudar(request, codigo):
    ok, orden = _accion(request, codigo, services.reanudar)
    if ok:
        messages.success(request, f"{orden.codigo} reanudada.")
    return _volver(request, orden)


@require_POST
@login_required
def diseno_subir(request, codigo):
    ok, orden = _accion(request, codigo, services.subir_diseno, request.FILES.get("archivo"))
    if ok:
        messages.success(request, "Versión de diseño subida. Queda por validar.")
    return redirect(orden)


def _decision_diseno(request, codigo, funcion, texto_ok):
    aprobado = request.POST.get("decision") == "aprobar"
    ok, orden = _accion(request, codigo, funcion, aprobado, request.POST.get("comentario"))
    if ok:
        messages.success(request, texto_ok if aprobado else "Diseño rechazado. Diseño debe subir una nueva versión.")
    return redirect(orden)


@require_POST
@login_required
def diseno_validar(request, codigo):
    return _decision_diseno(request, codigo, services.validar_diseno, "Diseño validado. Falta la respuesta del cliente.")


@require_POST
@login_required
def diseno_cliente(request, codigo):
    return _decision_diseno(request, codigo, services.respuesta_cliente, "Aceptación del cliente registrada. La orden se puede liberar.")


@login_required
@permisos.requiere_permiso(permisos.VER_TABLERO)
def diseno_archivo(request, pk):
    """Entrega el archivo solo a quien puede ver el diseño de esa orden (SEG-12).

    No basta con tener sesión: un operario solo accede a la orden que está en su
    área; Pantalla no descarga archivos de clientes.
    """
    version = get_object_or_404(
        VersionDiseno.objects.select_related("orden__etapa_actual__area"), pk=pk
    )
    permisos.exigir(request.user, permisos.VER_DISENO, version.orden)
    return FileResponse(version.archivo.open("rb"), content_type=version.tipo_contenido,
                        filename=version.nombre_original)
