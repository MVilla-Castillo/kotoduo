from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Administración crea usuarios y les asigna rol y área (HU06 CA1).

    is_staff / is_superuser no se editan: se derivan del rol (solo Administración).
    """

    list_display = ("username", "first_name", "last_name", "rol", "area", "is_active", "last_login")
    list_filter = ("rol", "area", "is_active")
    search_fields = ("username", "first_name", "last_name")
    ordering = ("username",)
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Datos personales", {"fields": ("first_name", "last_name")}),
        ("Rol y área", {"fields": ("rol", "area", "is_active")}),
        ("Fechas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("username", "first_name", "last_name", "rol", "area", "password1", "password2")}),
    )
    readonly_fields = ("last_login", "date_joined")
