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
    return redirect("mi_area" if request.user.rol in ROLES_MI_AREA else "tablero")


# Operario: sus etapas asignadas. Diseño: los diseños por subir.
ROLES_MI_AREA = {Rol.OPERARIO, Rol.DISENO}


def _por_responder(usuario, pendientes, en_produccion):
    """Órdenes que esperan una acción de este usuario (bandeja del tablero).

    Ventas: registrar la respuesta del cliente. Líder: asignar la etapa a un operario.
    """
    lista = []
    if permisos.puede(usuario, permisos.ACEPTAR_DISENO):
        lista += [(o, "Registrar la respuesta del cliente") for o in pendientes
                  if o.diseno_actual and o.diseno_actual.estado == VersionDiseno.Estado.POR_VALIDAR]
    if permisos.puede(usuario, permisos.ASIGNAR):
        lista += [(o, f"Asignar {o.etapa_actual.nombre} a un operario") for o in en_produccion
                  if o.asignado_a_id is None and not o.detenida]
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
    vacias = (["Esperando diseño"] if not pendientes else []) \
        + [str(area) for area, ordenes in columnas if not ordenes and area.id != usuario.area_id] \
        + (["Terminadas recientes"] if not terminadas else [])
    return {
        "detenidas": [o for o in en_produccion if o.detenida],  # aviso en el tablero (RF12, C8)
        "por_responder": _por_responder(usuario, pendientes, en_produccion),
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
    # Solo lo que la líder le asignó (R-05); las prioritarias van primero (orden del modelo).
    mias = [o for o in cola if o.asignado_a_id == usuario.pk]
    return {
        "actual": mias[0] if mias else None,
        "siguiente": mias[1] if len(mias) > 1 else None,
        "mas_mias": mias[2:],
        "total_mias": len(mias),
        "sin_asignar": sum(1 for o in cola if o.asignado_a_id is None),
    }


@login_required
def mi_area(request):
    if request.user.rol == Rol.DISENO:
        # Órdenes sin diseño en curso: nunca tuvieron versión o el cliente pidió cambios.
        return render(request, "produccion/mi_area_diseno.html", {
            "disenos_por_subir": Orden.objects.filter(estado=Estado.PENDIENTE_LIBERACION)
            .exclude(disenos__estado__in=VersionDiseno.ABIERTAS).prefetch_related("disenos"),
            "esperando_cliente": Orden.objects.filter(
                estado=Estado.PENDIENTE_LIBERACION, disenos__estado=VersionDiseno.Estado.POR_VALIDAR),
        })
    if request.user.rol not in ROLES_CON_AREA or request.user.area_id is None:
        return redirect("tablero")
    return render(request, "produccion/mi_area.html", _contexto_mi_area(request.user))


@login_parcial
def mi_area_siguiente(request):
    if request.user.rol not in ROLES_CON_AREA or request.user.area_id is None:
        return redirect("tablero")
    contexto = _contexto_mi_area(request.user)
    # Si la líder asignó un trabajo que pasa a ser el actual (p. ej., prioritario), se avisa
    # en vez de recargar sola la sección "En curso", que puede tener un formulario abierto.
    actual = contexto["actual"]
    contexto["actual_cambio"] = request.GET.get("actual", "") != (str(actual.pk) if actual else "")
    return render(request, "produccion/_mi_area_siguiente.html", contexto)


@login_required
@permisos.requiere_permiso(permisos.CREAR_ORDEN)
def orden_nueva(request):
    form = OrdenForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        orden = services.crear_orden(request.user, form.datos())
        messages.success(request, f"Orden {orden.codigo} registrada. Ahora Diseño sube el diseño para mostrarlo al cliente.")
        return redirect(orden)
    return render(request, "produccion/orden_nueva.html", {"form": form})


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
    if orden.estado == Estado.EN_PRODUCCION and permisos.puede(request.user, permisos.ASIGNAR, orden):
        personas = services.personas_del_area(orden.etapa_actual.area_id)
    versiones = list(orden.disenos.all())
    diseno = versiones[-1] if versiones else None
    # "Terminar etapa" es la acción principal solo para quien tiene la etapa asignada (RI-08).
    terminar_es_mio = orden.asignado_a_id == request.user.id
    return render(request, "produccion/orden_detalle.html", {
        "orden": orden, "ruta": ruta, "eventos": eventos, "personas": personas, "terminar_es_mio": terminar_es_mio,
        "versiones": versiones, "diseno": diseno,
        "puede_subir_nueva": diseno is None or diseno.estado == VersionDiseno.Estado.RECHAZADA,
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
def orden_asignar(request, codigo):
    prioritaria = request.POST.get("prioritaria") == "1"
    ok, orden = _accion(request, codigo, services.asignar, request.POST.get("persona"), prioritaria)
    if ok:
        extra = " Es prioritaria." if orden.prioritaria else ""
        messages.success(request, f"{orden.etapa_actual.nombre} de {orden.codigo} asignada a {orden.asignado_a}.{extra}")
    return _volver(request, orden)


@require_POST
@login_required
def orden_detener(request, codigo):
    ok, orden = _accion(request, codigo, services.detener, request.POST.get("motivo"))
    if ok:
        messages.success(request, f"{orden.codigo} detenida. La líder de producción ve el aviso en el tablero.")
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
        messages.success(request, "Versión de diseño subida. Ventas la muestra al cliente y registra su respuesta.")
    return redirect(orden)


@require_POST
@login_required
def diseno_cliente(request, codigo):
    aprobado = request.POST.get("decision") == "aprobar"
    ok, orden = _accion(request, codigo, services.respuesta_cliente, aprobado, request.POST.get("comentario"))
    if ok:
        if aprobado:
            messages.success(request, f"El cliente aceptó el diseño. {orden.codigo} pasó a producción: "
                                      f"{orden.etapa_actual.nombre} ({orden.etapa_actual.area}), esperando asignación.")
        else:
            messages.success(request, "Cambios registrados. Diseño debe subir una nueva versión.")
    return redirect(orden)


@login_required
@permisos.requiere_permiso(permisos.VER_TABLERO)
def diseno_archivo(request, pk):
    """Entrega el archivo solo a usuarios con sesión; el disco no tiene URL pública (SEG-12)."""
    version = get_object_or_404(VersionDiseno, pk=pk)
    return FileResponse(version.archivo.open("rb"), content_type=version.tipo_contenido,
                        filename=version.nombre_original)
