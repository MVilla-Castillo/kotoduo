from django.urls import path

from . import views

urlpatterns = [
    path("", views.panel, name="panel"),
    path("usuarios/nuevo/", views.formulario_usuario, name="usuario_nuevo"),
    path("usuarios/<int:pk>/", views.formulario_usuario, name="usuario_editar"),
    path("areas/nueva/", views.formulario_area, name="area_nueva"),
    path("areas/<int:pk>/", views.formulario_area, name="area_editar"),
    path("tipos/nuevo/", views.formulario_tipo, name="tipo_nuevo"),
    path("tipos/<int:pk>/", views.formulario_tipo, name="tipo_editar"),
]
