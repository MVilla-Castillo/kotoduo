"""Registro de inicios de sesión (SEG-09). Nunca se registran contraseñas."""
import logging

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

log = logging.getLogger("seguridad")


def _ip(request):
    return request.META.get("REMOTE_ADDR", "-") if request else "-"


@receiver(user_logged_in)
def login_ok(sender, request, user, **kwargs):
    log.info("LOGIN_OK usuario=%s rol=%s ip=%s", user.username, user.rol, _ip(request))


@receiver(user_login_failed)
def login_fallido(sender, credentials, request=None, **kwargs):
    log.warning("LOGIN_FALLIDO usuario=%s ip=%s", credentials.get("username", "-"), _ip(request))


@receiver(user_logged_out)
def logout(sender, request, user, **kwargs):
    log.info("LOGOUT usuario=%s ip=%s", getattr(user, "username", "-"), _ip(request))
