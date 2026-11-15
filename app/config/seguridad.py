"""Política de seguridad de contenido (SEG-05, CP-24).

Las plantillas no usan scripts ni estilos en línea, así que todo puede venir
solo del propio sitio. Las imágenes data: las usa el panel de administración.
"""

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "connect-src 'self'",
    "font-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])


class PoliticaDeContenido:
    """Agrega Content-Security-Policy a toda respuesta que no la traiga."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        respuesta = self.get_response(request)
        respuesta.headers.setdefault("Content-Security-Policy", CSP)
        return respuesta
