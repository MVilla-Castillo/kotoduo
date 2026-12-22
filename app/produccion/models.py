import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

USUARIO = settings.AUTH_USER_MODEL


class Area(models.Model):
    nombre = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "área"

    def __str__(self):
        return self.nombre


class TipoTrabajo(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    activo = models.BooleanField(default=True)
    tecnica = models.CharField("técnica habitual", max_length=80, blank=True)
    datos_ficha = models.TextField("datos de la ficha", blank=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "tipo de trabajo"
        verbose_name_plural = "tipos de trabajo"

    def __str__(self):
        return self.nombre

    def ficha_inicial(self):
        datos = [linea.strip().rstrip(":") for linea in self.datos_ficha.splitlines() if linea.strip()]
        return "\n".join(f"{dato}: " for dato in datos)


class Etapa(models.Model):
    tipo = models.ForeignKey(TipoTrabajo, on_delete=models.PROTECT, related_name="etapas")
    secuencia = models.PositiveSmallIntegerField()
    nombre = models.CharField(max_length=80)
    area = models.ForeignKey(Area, on_delete=models.PROTECT, related_name="etapas", verbose_name="área")

    class Meta:
        ordering = ["tipo", "secuencia"]
        constraints = [models.UniqueConstraint(fields=["tipo", "secuencia"], name="etapa_secuencia_unica")]

    def __str__(self):
        return f"{self.nombre} ({self.area})"

    def siguiente(self):
        for etapa in self.tipo.etapas.all():
            if etapa.secuencia > self.secuencia:
                return etapa
        return None

    def anterior(self):
        anterior = None
        for etapa in self.tipo.etapas.all():
            if etapa.secuencia < self.secuencia:
                anterior = etapa
        return anterior


class Orden(models.Model):
    class Estado(models.TextChoices):
        ESPERANDO_DISENO = "esperando_diseno", "Esperando diseño"
        EN_PRODUCCION = "en_produccion", "En producción"
        TERMINADA = "terminada", "Terminada"
        ANULADA = "anulada", "Anulada"

    CERRADAS = [Estado.TERMINADA, Estado.ANULADA]

    codigo = models.CharField("código", max_length=12, unique=True, null=True, editable=False)
    tipo = models.ForeignKey(
        TipoTrabajo, on_delete=models.PROTECT, related_name="ordenes", verbose_name="tipo de trabajo"
    )
    producto = models.CharField(max_length=120)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    tecnica = models.CharField("técnica", max_length=80)
    materiales = models.TextField(blank=True)
    fecha_entrega = models.DateField("fecha de entrega")
    ficha = models.JSONField(default=dict, blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.ESPERANDO_DISENO)
    etapa_actual = models.ForeignKey(Etapa, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    asignado_a = models.ForeignKey(USUARIO, null=True, blank=True, on_delete=models.PROTECT, related_name="asignadas")
    prioritaria = models.BooleanField(default=False)
    motivo_detencion = models.TextField("motivo de detención", blank=True)
    motivo_cambio = models.TextField("motivo del cambio de operario pedido", blank=True)
    motivo_anulacion = models.TextField("motivo de anulación", blank=True)
    creada_por = models.ForeignKey(USUARIO, on_delete=models.PROTECT, related_name="creadas")
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-prioritaria", "creada_en"]
        verbose_name = "orden de trabajo"
        verbose_name_plural = "órdenes de trabajo"
        indexes = [models.Index(fields=["estado"], name="orden_estado_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(cantidad__gt=0), name="orden_cantidad_positiva"),
            models.CheckConstraint(
                condition=models.Q(estado__in=["esperando_diseno", "en_produccion", "terminada", "anulada"]),
                name="orden_estado_valido",
            ),
            models.CheckConstraint(
                condition=models.Q(estado="en_produccion", etapa_actual__isnull=False)
                | (~models.Q(estado="en_produccion") & models.Q(etapa_actual__isnull=True)),
                name="orden_etapa_segun_estado",
            ),
        ]

    def __str__(self):
        return self.codigo or "Orden nueva"

    def get_absolute_url(self):
        return reverse("orden_detalle", args=[self.codigo])

    @property
    def detenida(self):
        return bool(self.motivo_detencion)

    @property
    def cerrada(self):
        return self.estado in self.CERRADAS

    @property
    def atrasada(self):
        return self.estado not in self.CERRADAS and self.fecha_entrega < timezone.localdate()

    @property
    def diseno_actual(self):
        versiones = list(self.disenos.all())
        return versiones[-1] if versiones else None

    @property
    def siguiente_paso(self):
        if self.estado == self.Estado.TERMINADA:
            return "Trabajo terminado."
        if self.estado == self.Estado.ANULADA:
            return "Orden anulada."
        if self.estado == self.Estado.ESPERANDO_DISENO:
            diseno = self.diseno_actual
            if diseno and diseno.estado == VersionDiseno.Estado.ESPERANDO:
                return "Ventas registra la respuesta del cliente."
            return "Diseño sube el diseño."
        if self.detenida:
            return "La líder, Administración o Ventas revisan el motivo y reanudan el trabajo."
        if self.asignado_a:
            return f"{self.asignado_a} termina {self.etapa_actual.nombre}."
        return f"La líder de producción asigna {self.etapa_actual.nombre} a un operario de {self.etapa_actual.area}."


FIRMAS_DISENO = {
    ".png": b"\x89PNG\r\n\x1a\n",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".pdf": b"%PDF-",
}
TIPOS_CONTENIDO = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".pdf": "application/pdf"}
MAX_BYTES_DISENO = 10 * 1024 * 1024


def validar_archivo_diseno(archivo):
    extension = Path(archivo.name).suffix.lower()
    if extension not in FIRMAS_DISENO:
        raise ValidationError("Solo se aceptan archivos PNG, JPG o PDF.")
    if archivo.size > MAX_BYTES_DISENO:
        raise ValidationError("El archivo supera los 10 MB.")
    firma = FIRMAS_DISENO[extension]
    archivo.seek(0)
    inicio = archivo.read(len(firma))
    archivo.seek(0)
    if inicio != firma:
        raise ValidationError("El contenido del archivo no corresponde a su extensión.")


def ruta_diseno(version, nombre):
    return f"disenos/{uuid.uuid4().hex}{Path(nombre).suffix.lower()}"


class VersionDiseno(models.Model):
    class Estado(models.TextChoices):
        ESPERANDO = "esperando", "Esperando al cliente"
        ACEPTADA = "aceptada", "Aceptada por el cliente"
        RECHAZADA = "rechazada", "Rechazada"

    ABIERTAS = [Estado.ESPERANDO, Estado.ACEPTADA]

    orden = models.ForeignKey(Orden, on_delete=models.PROTECT, related_name="disenos")
    numero = models.PositiveSmallIntegerField("versión")
    archivo = models.FileField(upload_to=ruta_diseno)
    nombre_original = models.CharField(max_length=255)
    sha256 = models.CharField("SHA-256", max_length=64)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.ESPERANDO)
    comentario = models.TextField(blank=True)
    subida_por = models.ForeignKey(USUARIO, on_delete=models.PROTECT, related_name="+")
    subida_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["orden", "numero"]
        verbose_name = "versión de diseño"
        verbose_name_plural = "versiones de diseño"
        constraints = [
            models.UniqueConstraint(fields=["orden", "numero"], name="diseno_version_unica"),
            models.UniqueConstraint(
                fields=["orden"],
                condition=models.Q(estado__in=["esperando", "aceptada"]),
                name="diseno_una_version_abierta",
            ),
        ]

    def __str__(self):
        return f"{self.orden} v{self.numero}"

    @property
    def tipo_contenido(self):
        return TIPOS_CONTENIDO[Path(self.archivo.name).suffix.lower()]

    @property
    def es_imagen(self):
        return self.tipo_contenido.startswith("image/")


class Evento(models.Model):
    class Accion(models.TextChoices):
        CREADA = "creada", "Creada"
        EDITADA = "editada", "Editada"
        DISENO_SUBIDO = "diseno_subido", "Diseño subido"
        DISENO_ACEPTADO = "diseno_aceptado", "Diseño aceptado por el cliente"
        DISENO_RECHAZADO = "diseno_rechazado", "Diseño rechazado"
        A_PRODUCCION = "a_produccion", "Pasó a producción"
        ASIGNADA = "asignada", "Asignada"
        AVANZADA = "avanzada", "Avanzada"
        TERMINADA = "terminada", "Terminada"
        DETENIDA = "detenida", "Detenida"
        REANUDADA = "reanudada", "Reanudada"
        CAMBIO_PEDIDO = "cambio_pedido", "Cambio de operario pedido"
        CAMBIO_RECHAZADO = "cambio_rechazado", "Cambio de operario rechazado"
        PRIORIDAD = "prioridad", "Prioridad cambiada"
        DEVUELTA = "devuelta", "Devuelta a la etapa anterior"
        ANULADA = "anulada", "Anulada"

    orden = models.ForeignKey(Orden, on_delete=models.PROTECT, related_name="eventos")
    usuario = models.ForeignKey(USUARIO, on_delete=models.PROTECT, related_name="eventos")
    accion = models.CharField("acción", max_length=20, choices=Accion.choices)
    etapa_origen = models.ForeignKey(Etapa, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    etapa_destino = models.ForeignKey(Etapa, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    detalle = models.JSONField(default=dict, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha", "id"]
        verbose_name_plural = "eventos"

    def __str__(self):
        return f"{self.orden} · {self.get_accion_display()} · {self.usuario}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionError("Los eventos no se modifican.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Los eventos no se eliminan.")
