import logging

from axes.models import AccessAttempt
from axes.utils import reset
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cuentas import permisos
from cuentas.models import Usuario
from produccion import services
from produccion.models import Area, TipoTrabajo

from .forms import AreaForm, EtapasFormSet, TipoTrabajoForm, UsuarioForm

log = logging.getLogger("seguridad")


def mostrar_formulario(request, titulo, form, etapas=None):
    return render(request, "administracion/formulario.html", {"titulo": titulo, "form": form, "etapas": etapas})


@login_required
def panel(request):
    permisos.exigir(request.user, permisos.ADMINISTRAR)
    usuarios = Usuario.objects.filter(is_superuser=False).select_related("area")
    return render(request, "administracion/panel.html", {
        "usuarios": usuarios.order_by("-is_active", "username"),
        "areas": Area.objects.all(),
        "tipos": TipoTrabajo.objects.prefetch_related("etapas__area"),
        "bloqueados": cuentas_bloqueadas(),
    })


def cuentas_bloqueadas():
    desde = timezone.now() - settings.AXES_COOLOFF_TIME
    intentos = AccessAttempt.objects.filter(
        failures_since_start__gte=settings.AXES_FAILURE_LIMIT, attempt_time__gte=desde,
    )
    return set(intentos.values_list("username", flat=True))


@require_POST
@login_required
def usuario_desbloquear(request, pk):
    permisos.exigir(request.user, permisos.ADMINISTRAR)
    usuario = get_object_or_404(Usuario, pk=pk, is_superuser=False)
    reset(username=usuario.username)
    log.info("DESBLOQUEO usuario=%s por=%s", usuario.username, request.user.username)
    messages.success(request, f"Cuenta {usuario.username} desbloqueada. Ya puede iniciar sesión.")
    return redirect("panel")


@login_required
def formulario_usuario(request, pk=None):
    permisos.exigir(request.user, permisos.ADMINISTRAR)
    usuario = Usuario()
    titulo = "Nuevo usuario"
    if pk:
        usuario = get_object_or_404(Usuario, pk=pk, is_superuser=False)
        titulo = f"Editar usuario {usuario.username}"
    form = UsuarioForm(request.POST or None, instance=usuario, editor=request.user)
    if form.is_valid():
        with transaction.atomic():
            form.save()
            services.liberar_asignaciones(request.user)
        messages.success(request, f"Usuario {usuario.username} guardado.")
        return redirect("panel")
    return mostrar_formulario(request, titulo, form)


@login_required
def formulario_area(request, pk=None):
    permisos.exigir(request.user, permisos.ADMINISTRAR)
    area = Area()
    titulo = "Nueva área"
    if pk:
        area = get_object_or_404(Area, pk=pk)
        titulo = f"Editar área {area.nombre}"
    form = AreaForm(request.POST or None, instance=area)
    if form.is_valid():
        form.save()
        messages.success(request, f"Área {area.nombre} guardada.")
        return redirect("panel")
    return mostrar_formulario(request, titulo, form)


@login_required
def formulario_tipo(request, pk=None):
    permisos.exigir(request.user, permisos.ADMINISTRAR)
    tipo = TipoTrabajo()
    titulo = "Nuevo tipo de trabajo"
    if pk:
        tipo = get_object_or_404(TipoTrabajo, pk=pk)
        titulo = f"Editar {tipo.nombre}"
    form = TipoTrabajoForm(request.POST or None, instance=tipo)
    etapas = EtapasFormSet(request.POST or None, instance=tipo)
    if form.is_valid() and etapas.is_valid():
        with transaction.atomic():
            form.save()
            guardar_etapas(tipo, etapas)
            services.liberar_asignaciones(request.user)
        messages.success(request, f"Tipo de trabajo {tipo.nombre} guardado.")
        return redirect("panel")
    return mostrar_formulario(request, titulo, form, etapas)


def guardar_etapas(tipo, etapas):
    siguiente = 1
    ultima = tipo.etapas.last()
    if ultima:
        siguiente = ultima.secuencia + 1
    for etapa in etapas.save(commit=False):
        if etapa.secuencia is None:
            etapa.secuencia = siguiente
            siguiente += 1
        etapa.save()
