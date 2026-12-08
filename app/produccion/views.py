from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ValidationError
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_headers

from cuentas import permisos
from cuentas.models import Rol

from . import services
from .forms import OrdenForm
from .models import Area, Orden, VersionDiseno

Estado = Orden.Estado


def con_sesion(vista):
    def revisar(request, *args, **kwargs):
        if request.user.is_authenticated:
            return vista(request, *args, **kwargs)
        if request.headers.get("HX-Request"):
            return HttpResponse(headers={"HX-Redirect": reverse("login")})
        return redirect_to_login(request.get_full_path())

    return revisar


def es_refresco(request):
    return request.headers.get("HX-Request") == "true"


@login_required
def inicio(request):
    if request.user.rol in (Rol.OPERARIO, Rol.DISENO):
        return redirect("mi_area")
    return redirect("tablero")


@con_sesion
@vary_on_headers("HX-Request")
def tablero(request):
    en_produccion = list(
        Orden.objects.filter(estado=Estado.EN_PRODUCCION)
        .select_related("etapa_actual__tipo", "asignado_a")
        .prefetch_related("etapa_actual__tipo__etapas__area")
    )
    columnas = []
    for area in Area.objects.all():
        ordenes_del_area = [orden for orden in en_produccion if orden.etapa_actual.area_id == area.id]
        columnas.append((area, ordenes_del_area))
    plantilla = "produccion/tablero.html"
    if es_refresco(request):
        plantilla = "produccion/tablero_refresco.html"
    return render(request, plantilla, {
        "esperando": Orden.objects.filter(estado=Estado.ESPERANDO_DISENO).prefetch_related("disenos"),
        "columnas": columnas,
        "terminadas": Orden.objects.filter(estado=Estado.TERMINADA).order_by("-actualizada_en")[:10],
        "detenidas": [orden for orden in en_produccion if orden.detenida],
        "cambios_pedidos": [orden for orden in en_produccion if orden.motivo_cambio],
    })


@con_sesion
@vary_on_headers("HX-Request")
def mi_area(request):
    usuario = request.user
    if usuario.rol == Rol.DISENO:
        esperando = Orden.objects.filter(estado=Estado.ESPERANDO_DISENO)
        return render(request, "produccion/mi_area_diseno.html", {
            "por_subir": esperando.exclude(disenos__estado__in=VersionDiseno.ABIERTAS),
            "esperando_cliente": esperando.filter(disenos__estado=VersionDiseno.Estado.ESPERANDO),
        })
    if usuario.rol != Rol.OPERARIO:
        return redirect("tablero")
    asignadas = Orden.objects.filter(estado=Estado.EN_PRODUCCION, asignado_a=usuario)
    mias = list(asignadas.select_related("etapa_actual__area"))
    actual = mias[0] if mias else None
    codigo_actual = actual.codigo if actual else ""
    codigo_en_pantalla = request.GET.get("actual", codigo_actual)
    plantilla = "produccion/mi_area.html"
    if es_refresco(request):
        plantilla = "produccion/_siguientes.html"
    return render(request, plantilla, {
        "actual": actual,
        "siguientes": mias[1:],
        "cambio": codigo_en_pantalla != codigo_actual,
    })


@login_required
def orden_nueva(request):
    permisos.exigir(request.user, permisos.CREAR_ORDEN)
    form = OrdenForm(request.POST or None)
    if form.is_valid():
        orden = services.crear_orden(request.user, form.datos())
        messages.success(request, f"Orden {orden.codigo} registrada. Ahora Diseño sube el diseño.")
        return redirect(orden)
    return render(request, "produccion/orden_form.html", {
        "form": form, "titulo": "Nueva orden de trabajo", "volver": reverse("tablero"),
    })


@login_required
def orden_editar(request, codigo):
    orden = get_object_or_404(Orden, codigo=codigo)
    permisos.exigir(request.user, permisos.EDITAR_ORDEN, orden)
    form = OrdenForm(request.POST or None, instance=orden)
    if form.is_valid():
        try:
            services.editar_orden(orden, request.user, form.datos())
            messages.success(request, f"Orden {orden.codigo} actualizada.")
            return redirect(orden)
        except ValidationError as error:
            form.add_error(None, error)
    return render(request, "produccion/orden_form.html", {
        "form": form, "titulo": f"Editar {orden.codigo}", "volver": orden.get_absolute_url(),
    })


@login_required
def orden_detalle(request, codigo):
    ordenes = Orden.objects.select_related("tipo", "etapa_actual__area", "asignado_a", "creada_por")
    orden = get_object_or_404(ordenes, codigo=codigo)
    contexto = {
        "orden": orden,
        "ruta": orden.tipo.etapas.select_related("area"),
        "versiones": orden.disenos.select_related("subida_por"),
        "diseno": orden.diseno_actual,
        "eventos": None,
        "operarios": None,
    }
    if permisos.puede(request.user, permisos.ADMINISTRAR):
        contexto["eventos"] = orden.eventos.select_related("usuario", "etapa_origen", "etapa_destino")
    if orden.estado == Estado.EN_PRODUCCION and permisos.puede(request.user, permisos.ASIGNAR, orden):
        contexto["operarios"] = services.operarios_del_area(orden.etapa_actual.area_id)
    return render(request, "produccion/orden_detalle.html", contexto)


def ejecutar(request, codigo, accion, *datos, exito):
    orden = get_object_or_404(Orden, codigo=codigo)
    try:
        accion(orden, request.user, *datos)
        messages.success(request, f"{orden.codigo}: {exito}")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return volver(request, orden)


def volver(request, orden):
    if request.POST.get("volver") == "mi_area":
        return redirect("mi_area")
    return redirect(orden)


@require_POST
@login_required
def orden_avanzar(request, codigo):
    orden = get_object_or_404(Orden, codigo=codigo)
    try:
        orden = services.avanzar(orden, request.user, request.POST.get("etapa"))
        mensaje = f"{orden.codigo}: etapa terminada."
        if orden.asignado_a_id == request.user.pk:
            mensaje += f" Sigues con: {orden.etapa_actual.nombre}."
        messages.success(request, mensaje)
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return volver(request, orden)


@require_POST
@login_required
def orden_asignar(request, codigo):
    operario = request.POST.get("operario")
    prioritaria = request.POST.get("prioritaria") == "1"
    return ejecutar(request, codigo, services.asignar, operario, prioritaria, exito="etapa asignada.")


@require_POST
@login_required
def orden_detener(request, codigo):
    return ejecutar(request, codigo, services.detener, request.POST.get("motivo"), exito="trabajo detenido.")


@require_POST
@login_required
def orden_pedir_cambio(request, codigo):
    exito = "pediste el cambio de operario. La líder lo verá en el tablero."
    return ejecutar(request, codigo, services.pedir_cambio, request.POST.get("motivo"), exito=exito)


@require_POST
@login_required
def orden_reanudar(request, codigo):
    return ejecutar(request, codigo, services.reanudar, exito="trabajo reanudado.")


@require_POST
@login_required
def diseno_subir(request, codigo):
    return ejecutar(request, codigo, services.subir_diseno, request.FILES.get("archivo"), exito="diseño subido.")


@require_POST
@login_required
def diseno_cliente(request, codigo):
    aceptado = request.POST.get("decision") == "aceptar"
    comentario = request.POST.get("comentario")
    exito = "respuesta del cliente registrada."
    return ejecutar(request, codigo, services.respuesta_cliente, aceptado, comentario, exito=exito)


@login_required
def diseno_archivo(request, pk):
    version = get_object_or_404(VersionDiseno, pk=pk)
    archivo = version.archivo.open("rb")
    return FileResponse(archivo, content_type=version.tipo_contenido, filename=version.nombre_original)
