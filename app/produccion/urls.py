from django.urls import path

from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("tablero/", views.tablero, name="tablero"),
    path("tablero/parcial/", views.tablero_parcial, name="tablero_parcial"),
    path("mi-area/", views.mi_area, name="mi_area"),
    path("mi-area/siguiente/", views.mi_area_siguiente, name="mi_area_siguiente"),
    path("ordenes/nueva/", views.orden_nueva, name="orden_nueva"),
    path("ordenes/<str:codigo>/", views.orden_detalle, name="orden_detalle"),
    path("ordenes/<str:codigo>/editar/", views.orden_editar, name="orden_editar"),
    path("ordenes/<str:codigo>/liberar/", views.orden_liberar, name="orden_liberar"),
    path("ordenes/<str:codigo>/tomar/", views.orden_tomar, name="orden_tomar"),
    path("ordenes/<str:codigo>/avanzar/", views.orden_avanzar, name="orden_avanzar"),
    path("ordenes/<str:codigo>/priorizar/", views.orden_priorizar, name="orden_priorizar"),
    path("ordenes/<str:codigo>/detener/", views.orden_detener, name="orden_detener"),
    path("ordenes/<str:codigo>/reanudar/", views.orden_reanudar, name="orden_reanudar"),
    path("ordenes/<str:codigo>/diseno/subir/", views.diseno_subir, name="diseno_subir"),
    path("ordenes/<str:codigo>/diseno/validar/", views.diseno_validar, name="diseno_validar"),
    path("ordenes/<str:codigo>/diseno/cliente/", views.diseno_cliente, name="diseno_cliente"),
    path("disenos/<int:pk>/", views.diseno_archivo, name="diseno_archivo"),
]
