"""Permite a las plantillas mostrar solo las acciones permitidas.

Ocultar un botón es solo comodidad: la autorización real está en el servidor.
Uso: {% puede user "avanzar" orden as ok %}
"""
from django import template

from cuentas import permisos

register = template.Library()


@register.simple_tag
def puede(usuario, accion, orden=None):
    return permisos.puede(usuario, accion, orden)
