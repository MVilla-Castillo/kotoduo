from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ValidationError
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.vary import vary_on_headers

from cuentas import permisos
from cuentas.models import Rol

from . import services
from .forms import OrdenForm
from .models import Area, Orden, TipoTrabajo, VersionDiseno

Estado = Orden.Estado


def con_sesion(vista):
    def revisar(request, *args, **kwargs):
        if request.user.is_authenticated:
            return vista(request, *args, **kwargs)
        if request.headers.get("HX-Request"):
            return HttpResponse(headers={"HX-Redirect": reverse("login")})
        return redirect_to_login(request.get_full_path())

    return revisar


def solo_post(vista):
    def revisar(request, codigo):
        if request.method != "POST":
            messages.info(request, "La acción no se registró. Revise la orden y vuelva a intentarlo.")
            return redirect("orden_detalle", codigo=codigo)
        return vista(request, codigo)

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
    operarios = {}
    for operario in services.operarios_activos():
        operarios.setdefault(operario.area_id, []).append(operario)
    for orden in en_produccion:
        orden.operarios = operarios.get(orden.etapa_actual.area_id, [])
    columnas = []
    for area in Area.objects.all():
        ordenes_del_area = [orden for orden in en_produccion if orden.etapa_actual.area_id == area.id]
        columnas.append((area, ordenes_del_area))
    esperando = list(Orden.objects.filter(estado=Estado.ESPERANDO_DISENO).prefetch_related("disenos"))
    plantilla = "produccion/tablero.html"
    if es_refresco(request):
        plantilla = "produccion/tablero_refresco.html"
    return render(request, plantilla, {
        "esperando": esperando,
        "columnas": columnas,
        "terminadas": Orden.objects.filter(estado=Estado.TERMINADA).order_by("-actualizada_en")[:10],
        "detenidas": [orden for orden in en_produccion if orden.detenida],
        "por_asignar": [orden for orden in en_produccion if not orden.asignado_a_id and not orden.detenida],
        "cambios_pedidos": [orden for orden in en_produccion if orden.motivo_cambio],
        "por_responder": [orden for orden in esperando if espera_al_cliente(orden)],
    })


def espera_al_cliente(orden):
    diseno = orden.diseno_actual
    return diseno is not None and diseno.estado == VersionDiseno.Estado.ESPERANDO


@con_sesion
@vary_on_headers("HX-Request")
def mi_area(request):
    usuario = request.user
    if usuario.rol == Rol.DISENO:
        esperando = Orden.objects.filter(estado=Estado.ESPERANDO_DISENO).prefetch_related("disenos")
        plantilla = "produccion/mi_area_diseno.html"
        if es_refresco(request):
            plantilla = "produccion/_disenos.html"
        return render(request, plantilla, {
            "por_subir": esperando.exclude(disenos__estado__in=VersionDiseno.ABIERTAS),
            "esperando_cliente": esperando.filter(disenos__estado=VersionDiseno.Estado.ESPERANDO),
        })
    if usuario.rol != Rol.OPERARIO:
        return redirect("tablero")
    asignadas = Orden.objects.filter(estado=Estado.EN_PRODUCCION, asignado_a=usuario)
    asignadas = asignadas.select_related("etapa_actual__area")
    mias = [orden for orden in asignadas if not orden.detenida]
    actual = mias[0] if mias else None
    firma = ""
    if actual:
        firma = f"{actual.codigo}:{actual.etapa_actual_id}:{actual.actualizada_en.timestamp()}"
    en_pantalla = request.GET.get("actual", firma)
    plantilla = "produccion/mi_area.html"
    if es_refresco(request):
        if firma and not en_pantalla:
            return HttpResponse(headers={"HX-Refresh": "true"})
        plantilla = "produccion/mi_area_refresco.html"
    return render(request, plantilla, {
        "actual": actual,
        "siguientes": mias[1:],
        "detenidas": [orden for orden in asignadas if orden.detenida],
        "firma": firma,
        "cambio": en_pantalla != firma,
    })


@login_required
def orden_nueva(request):
    permisos.exigir(request.user, permisos.CREAR_ORDEN)
    tipos = TipoTrabajo.objects.filter(activo=True)
    tipo = None
    if request.GET.get("tipo", "").isdigit():
        tipo = tipos.filter(pk=request.GET["tipo"]).first()
    if request.method == "GET" and tipo is None:
        return render(request, "produccion/orden_tipo.html", {"tipos": tipos})
    inicial = {}
    if tipo:
        inicial = {"tipo": tipo, "tecnica": tipo.tecnica, "ficha_texto": tipo.ficha_inicial()}
    form = OrdenForm(request.POST or None, initial=inicial)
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
        "devolver_a": None,
    }
    if permisos.puede(request.user, permisos.ADMINISTRAR):
        contexto["eventos"] = orden.eventos.select_related("usuario", "etapa_origen", "etapa_destino")
    if orden.estado == Estado.EN_PRODUCCION and permisos.puede(request.user, permisos.ASIGNAR, orden):
        contexto["operarios"] = services.operarios_del_area(orden.etapa_actual.area_id)
    if orden.estado in (Estado.EN_PRODUCCION, Estado.TERMINADA) and permisos.puede(request.user, permisos.DEVOLVER):
        contexto["devolver_a"] = services.destino_al_devolver(orden) or "Esperando diseño"
    return render(request, "produccion/orden_detalle.html", contexto)


def ejecutar(request, codigo, accion, *datos, exito):
    orden = get_object_or_404(Orden, codigo=codigo)
    try:
        orden = accion(orden, request.user, *datos)
        messages.success(request, f"{orden.codigo}: {exito} Ahora: {orden.siguiente_paso}")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return volver(request, orden)


def volver(request, orden):
    destino = request.POST.get("volver")
    if request.user.rol in (Rol.OPERARIO, Rol.DISENO):
        destino = "mi_area"
    if destino in ("mi_area", "tablero"):
        return redirect(destino)
    return redirect(orden)


@solo_post
@login_required
def orden_avanzar(request, codigo):
    orden = get_object_or_404(Orden, codigo=codigo)
    try:
        orden = services.avanzar(orden, request.user, request.POST.get("etapa"))
        siguiente = f"Ahora: {orden.siguiente_paso}"
        if orden.asignado_a_id == request.user.pk:
            siguiente = f"Sigue con: {orden.etapa_actual.nombre}."
        messages.success(request, f"{orden.codigo}: etapa terminada. {siguiente}")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return volver(request, orden)


@solo_post
@login_required
def orden_asignar(request, codigo):
    return ejecutar(request, codigo, services.asignar, request.POST.get("operario"), exito="etapa asignada.")


@solo_post
@login_required
def orden_prioridad(request, codigo):
    prioritaria = request.POST.get("prioritaria") == "1"
    exito = "marcada como prioritaria." if prioritaria else "ya no es prioritaria."
    return ejecutar(request, codigo, services.cambiar_prioridad, prioritaria, exito=exito)


@solo_post
@login_required
def orden_mantener(request, codigo):
    return ejecutar(request, codigo, services.mantener_asignacion, exito="se mantiene la asignación.")


@solo_post
@login_required
def orden_detener(request, codigo):
    return ejecutar(request, codigo, services.detener, request.POST.get("motivo"), exito="trabajo detenido.")


@solo_post
@login_required
def orden_pedir_cambio(request, codigo):
    exito = "pidió el cambio de operario. La líder lo verá en el tablero."
    return ejecutar(request, codigo, services.pedir_cambio, request.POST.get("motivo"), exito=exito)


@solo_post
@login_required
def orden_reanudar(request, codigo):
    return ejecutar(request, codigo, services.reanudar, exito="trabajo reanudado.")


@solo_post
@login_required
def diseno_subir(request, codigo):
    return ejecutar(request, codigo, services.subir_diseno, request.FILES.get("archivo"), exito="diseño subido.")


@solo_post
@login_required
def diseno_cliente(request, codigo):
    aceptado = request.POST.get("decision") == "aceptar"
    comentario = request.POST.get("comentario")
    exito = "el cliente aceptó el diseño." if aceptado else "el cliente pidió cambios."
    return ejecutar(request, codigo, services.respuesta_cliente, aceptado, comentario, exito=exito)


@login_required
def diseno_archivo(request, pk):
    version = get_object_or_404(VersionDiseno, pk=pk)
    archivo = version.archivo.open("rb")
    return FileResponse(archivo, content_type=version.tipo_contenido, filename=version.nombre_original)


@solo_post
@login_required
def orden_devolver(request, codigo):
    return ejecutar(request, codigo, services.devolver, request.POST.get("motivo"), exito="orden devuelta.")


@solo_post
@login_required
def orden_anular(request, codigo):
    return ejecutar(request, codigo, services.anular, request.POST.get("motivo"), exito="orden anulada.")
