import logging

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

log = logging.getLogger("seguridad")


def ip(request):
    if request is None:
        return None
    return request.META.get("HTTP_X_REAL_IP", request.META.get("REMOTE_ADDR"))


@receiver(user_logged_in)
def login_ok(sender, request, user, **kwargs):
    log.info("LOGIN_OK usuario=%s rol=%s ip=%s", user.username, user.rol, ip(request))


@receiver(user_login_failed)
def login_fallido(sender, credentials, request=None, **kwargs):
    log.warning("LOGIN_FALLIDO usuario=%s ip=%s", credentials.get("username", "-"), ip(request))


@receiver(user_logged_out)
def logout(sender, request, user, **kwargs):
    log.info("LOGOUT usuario=%s ip=%s", getattr(user, "username", "-"), ip(request))
