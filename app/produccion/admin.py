from django.contrib import admin

from .models import Area, Etapa, Evento, Orden, TipoTrabajo, VersionDiseno

admin.site.register(Area)


class EtapaEnLinea(admin.TabularInline):
    model = Etapa
    extra = 1


@admin.register(TipoTrabajo)
class TipoTrabajoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activo")
    inlines = [EtapaEnLinea]


class SoloLectura(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Orden)
class OrdenAdmin(SoloLectura):
    list_display = ("codigo", "tipo", "producto", "estado", "etapa_actual", "fecha_entrega")
    list_filter = ("estado", "tipo")


@admin.register(Evento)
class EventoAdmin(SoloLectura):
    list_display = ("fecha", "orden", "accion", "usuario")
    list_filter = ("accion",)


@admin.register(VersionDiseno)
class VersionDisenoAdmin(SoloLectura):
    list_display = ("orden", "numero", "estado", "subida_por", "subida_en")
