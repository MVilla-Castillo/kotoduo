from django.urls import path

from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("tablero/", views.tablero, name="tablero"),
    path("mi-area/", views.mi_area, name="mi_area"),
    path("ordenes/nueva/", views.orden_nueva, name="orden_nueva"),
    path("ordenes/<str:codigo>/", views.orden_detalle, name="orden_detalle"),
    path("ordenes/<str:codigo>/editar/", views.orden_editar, name="orden_editar"),
    path("ordenes/<str:codigo>/avanzar/", views.orden_avanzar, name="orden_avanzar"),
    path("ordenes/<str:codigo>/asignar/", views.orden_asignar, name="orden_asignar"),
    path("ordenes/<str:codigo>/prioridad/", views.orden_prioridad, name="orden_prioridad"),
    path("ordenes/<str:codigo>/mantener/", views.orden_mantener, name="orden_mantener"),
    path("ordenes/<str:codigo>/detener/", views.orden_detener, name="orden_detener"),
    path("ordenes/<str:codigo>/pedir-cambio/", views.orden_pedir_cambio, name="orden_pedir_cambio"),
    path("ordenes/<str:codigo>/reanudar/", views.orden_reanudar, name="orden_reanudar"),
    path("ordenes/<str:codigo>/devolver/", views.orden_devolver, name="orden_devolver"),
    path("ordenes/<str:codigo>/anular/", views.orden_anular, name="orden_anular"),
    path("ordenes/<str:codigo>/diseno/subir/", views.diseno_subir, name="diseno_subir"),
    path("ordenes/<str:codigo>/diseno/cliente/", views.diseno_cliente, name="diseno_cliente"),
    path("disenos/<int:pk>/", views.diseno_archivo, name="diseno_archivo"),
]
