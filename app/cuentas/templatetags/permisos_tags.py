from django import template

from cuentas import permisos

register = template.Library()


@register.simple_tag
def puede(usuario, accion, orden=None):
    return permisos.puede(usuario, accion, orden)
