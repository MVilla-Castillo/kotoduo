from django.contrib import admin

from .models import Area, EtapaPlantilla, Evento, Orden, TipoTrabajo, VersionDiseno


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "orden", "activa")
    list_editable = ("orden", "activa")


class EtapaInline(admin.TabularInline):
    model = EtapaPlantilla
    extra = 1
    ordering = ("secuencia",)


@admin.register(TipoTrabajo)
class TipoTrabajoAdmin(admin.ModelAdmin):
    """Configuración de la ruta de etapas por tipo de trabajo (RF03, RNF09)."""

    list_display = ("nombre", "activo")
    inlines = [EtapaInline]


class SoloLectura(admin.ModelAdmin):
    """Órdenes y eventos solo cambian mediante los servicios del flujo (con auditoría)."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Orden)
class OrdenAdmin(SoloLectura):
    list_display = ("codigo", "tipo", "producto", "cantidad", "estado", "etapa_actual", "prioritaria", "fecha_entrega")
    list_filter = ("estado", "tipo")
    search_fields = ("codigo", "producto")


@admin.register(Evento)
class EventoAdmin(SoloLectura):
    list_display = ("fecha", "orden", "accion", "usuario", "etapa_origen", "etapa_destino")
    list_filter = ("accion",)
    search_fields = ("orden__codigo", "usuario__username")


@admin.register(VersionDiseno)
class VersionDisenoAdmin(SoloLectura):
    list_display = ("orden", "numero", "estado", "subida_por", "subida_en", "sha256")
    list_filter = ("estado",)
    search_fields = ("orden__codigo",)
