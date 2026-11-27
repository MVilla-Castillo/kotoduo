from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

admin.site.site_header = "Kotoduo · Desarrolladores"
admin.site.site_title = "Kotoduo"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/login/", auth_views.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("cuentas/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("administracion/", include("administracion.urls")),
    path("", include("produccion.urls")),
]
