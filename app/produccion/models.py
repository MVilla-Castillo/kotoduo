import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Area(models.Model):
    nombre = models.CharField(max_length=60, unique=True)
    orden = models.PositiveSmallIntegerField(default=0, help_text="Posición en el tablero.")
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ["orden", "nombre"]
        verbose_name = "área"
        verbose_name_plural = "áreas"

    def __str__(self):
        return self.nombre


class TipoTrabajo(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField("descripción", blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "tipo de trabajo"
        verbose_name_plural = "tipos de trabajo"

    def __str__(self):
        return self.nombre

    def primera_etapa(self):
        return self.etapas.order_by("secuencia").first()


class EtapaPlantilla(models.Model):
    """Paso de la ruta de un tipo de trabajo; define en qué área se ejecuta (RF03)."""

    tipo = models.ForeignKey(TipoTrabajo, on_delete=models.PROTECT, related_name="etapas")
    secuencia = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    nombre = models.CharField(max_length=80)
    area = models.ForeignKey(Area, verbose_name="área", on_delete=models.PROTECT, related_name="etapas")

    class Meta:
        ordering = ["tipo", "secuencia"]
        verbose_name = "etapa"
        verbose_name_plural = "etapas"
        constraints = [
            models.UniqueConstraint(fields=["tipo", "secuencia"], name="etapa_secuencia_unica_por_tipo"),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.area})"

    def siguiente(self):
        return (
            EtapaPlantilla.objects.filter(tipo_id=self.tipo_id, secuencia__gt=self.secuencia)
            .select_related("area")
            .order_by("secuencia")
            .first()
        )


class Orden(models.Model):
    """Orden de trabajo con su ficha de producción: fuente única por trabajo (N1)."""

    class Estado(models.TextChoices):
        PENDIENTE_LIBERACION = "pendiente_liberacion", "Pendiente de liberación"
        EN_PRODUCCION = "en_produccion", "En producción"
        TERMINADA = "terminada", "Terminada"

    codigo = models.CharField("código", max_length=12, unique=True, null=True, editable=False)
    tipo = models.ForeignKey(
        TipoTrabajo, verbose_name="tipo de trabajo", on_delete=models.PROTECT, related_name="ordenes"
    )
    producto = models.CharField(max_length=120)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    tecnica = models.CharField("técnica", max_length=80)
    materiales = models.TextField(blank=True)
    fecha_entrega = models.DateField("fecha de entrega")
    ficha = models.JSONField(default=dict, blank=True, help_text="Datos variables: tallas, medidas, colores…")
    estado = models.CharField(max_length=25, choices=Estado.choices, default=Estado.PENDIENTE_LIBERACION)
    etapa_actual = models.ForeignKey(
        EtapaPlantilla, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    asignado_a = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="ordenes_asignadas"
    )
    prioritaria = models.BooleanField(default=False)
    motivo_detencion = models.TextField("motivo de detención", blank=True, help_text="Vacío si la orden no está detenida.")
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ordenes_creadas")
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        # Las prioritarias quedan primeras en todas las colas (HU02 CA2).
        ordering = ["-prioritaria", "creada_en", "id"]
        verbose_name = "orden de trabajo"
        verbose_name_plural = "órdenes de trabajo"
        # Filtro de las consultas del tablero y de Mi área (RNF03).
        indexes = [models.Index(fields=["estado", "etapa_actual"], name="orden_estado_etapa_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(cantidad__gt=0), name="orden_cantidad_positiva"),
            models.CheckConstraint(
                condition=models.Q(estado__in=["pendiente_liberacion", "en_produccion", "terminada"]),
                name="orden_estado_valido",
            ),
            # Solo una orden en producción tiene etapa actual.
            models.CheckConstraint(
                condition=(
                    models.Q(estado="en_produccion", etapa_actual__isnull=False)
                    | (~models.Q(estado="en_produccion") & models.Q(etapa_actual__isnull=True))
                ),
                name="orden_etapa_coherente_con_estado",
            ),
        ]

    def __str__(self):
        return self.codigo or f"Orden {self.pk}"

    def get_absolute_url(self):
        return reverse("orden_detalle", args=[self.codigo])

    @property
    def esta_atrasada(self):
        return self.estado != self.Estado.TERMINADA and self.fecha_entrega < timezone.localdate()

    @property
    def aviso_entrega(self):
        """Urgencia para tarjetas y ficha: atrasada o por vencer en 2 días o menos."""
        if self.estado == self.Estado.TERMINADA:
            return ""
        dias = (self.fecha_entrega - timezone.localdate()).days
        if dias < 0:
            return "Atrasada"
        return {0: "Vence hoy", 1: "Vence mañana", 2: "Vence en 2 días"}.get(dias, "")

    def etapa_siguiente(self):
        return self.etapa_actual.siguiente() if self.etapa_actual_id else None

    @property
    def detenida(self):
        return bool(self.motivo_detencion)

    @property
    def diseno_actual(self):
        """Última versión de diseño (aprovecha prefetch_related("disenos") si se usó)."""
        versiones = list(self.disenos.all())
        return versiones[-1] if versiones else None


# Tipos de archivo de diseño permitidos: extensión → (firma inicial, tipo MIME) (SEG-12).
TIPOS_DISENO = {
    ".png": (b"\x89PNG\r\n\x1a\n", "image/png"),
    ".jpg": (b"\xff\xd8\xff", "image/jpeg"),
    ".jpeg": (b"\xff\xd8\xff", "image/jpeg"),
    ".pdf": (b"%PDF-", "application/pdf"),
}
MAX_BYTES_DISENO = 10 * 1024 * 1024


def validar_archivo_diseno(archivo):
    """PNG, JPG o PDF de hasta 10 MB cuyo contenido coincide con la extensión."""
    extension = Path(archivo.name).suffix.lower()
    if extension not in TIPOS_DISENO:
        raise ValidationError("Solo se aceptan archivos PNG, JPG o PDF.")
    if archivo.size > MAX_BYTES_DISENO:
        raise ValidationError("El archivo supera los 10 MB.")
    firma = TIPOS_DISENO[extension][0]
    archivo.seek(0)
    inicio = archivo.read(len(firma))
    archivo.seek(0)
    if inicio != firma:
        raise ValidationError("El contenido del archivo no corresponde a su extensión.")


def _ruta_diseno(version, nombre):
    # El nombre original no llega al disco: se guarda un nombre aleatorio (SEG-12).
    return f"disenos/{uuid.uuid4().hex}{Path(nombre).suffix.lower()}"


class VersionDiseno(models.Model):
    """Versión del diseño de una orden (HU05).

    El archivo queda en el repositorio documental local (MEDIA_ROOT/disenos) y la
    base guarda sus metadatos: versión, huella SHA-256, estado y responsable.
    Flujo: Diseño sube → Coordinación valida (S1) → Ventas registra la respuesta del
    cliente (C5). Un rechazo exige comentario y Diseño sube una versión nueva.
    """

    class Estado(models.TextChoices):
        POR_VALIDAR = "por_validar", "Por validar"
        VALIDADA = "validada", "Validada, espera al cliente"
        ACEPTADA = "aceptada", "Aceptada por el cliente"
        RECHAZADA = "rechazada", "Rechazada"

    ABIERTAS = [Estado.POR_VALIDAR, Estado.VALIDADA, Estado.ACEPTADA]

    orden = models.ForeignKey(Orden, on_delete=models.PROTECT, related_name="disenos")
    numero = models.PositiveSmallIntegerField("versión")
    archivo = models.FileField(upload_to=_ruta_diseno)
    nombre_original = models.CharField(max_length=255)
    sha256 = models.CharField("SHA-256", max_length=64)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.POR_VALIDAR)
    comentario = models.TextField(blank=True)
    subida_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    subida_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["orden", "numero"]
        verbose_name = "versión de diseño"
        verbose_name_plural = "versiones de diseño"
        constraints = [
            models.UniqueConstraint(fields=["orden", "numero"], name="diseno_version_unica"),
            # A lo más una versión en curso o aceptada por orden.
            models.UniqueConstraint(
                fields=["orden"], condition=models.Q(estado__in=["por_validar", "validada", "aceptada"]),
                name="diseno_una_version_abierta",
            ),
        ]

    def __str__(self):
        return f"{self.orden} v{self.numero}"

    @property
    def tipo_contenido(self):
        return TIPOS_DISENO[Path(self.archivo.name).suffix.lower()][1]

    @property
    def es_imagen(self):
        return self.tipo_contenido.startswith("image/")


class Evento(models.Model):
    """Historial de solo inserción (RF14, RNF08). La base de datos impide UPDATE/DELETE."""

    class Accion(models.TextChoices):
        CREADA = "creada", "Creada"
        EDITADA = "editada", "Editada"
        LIBERADA = "liberada", "Liberada"
        TOMADA = "tomada", "Tomada"
        AVANZADA = "avanzada", "Avanzada"
        TERMINADA = "terminada", "Terminada"
        PRIORIZADA = "priorizada", "Priorizada y asignada"
        DETENIDA = "detenida", "Detenida"
        REANUDADA = "reanudada", "Reanudada"
        DISENO_SUBIDO = "diseno_subido", "Diseño subido"
        DISENO_VALIDADO = "diseno_validado", "Diseño validado"
        DISENO_ACEPTADO = "diseno_aceptado", "Diseño aceptado por el cliente"
        DISENO_RECHAZADO = "diseno_rechazado", "Diseño rechazado"

    orden = models.ForeignKey(Orden, on_delete=models.PROTECT, related_name="eventos")
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="eventos")
    accion = models.CharField("acción", max_length=20, choices=Accion.choices)
    etapa_origen = models.ForeignKey(EtapaPlantilla, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    etapa_destino = models.ForeignKey(EtapaPlantilla, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    detalle = models.JSONField(default=dict, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha", "id"]
        verbose_name = "evento"
        verbose_name_plural = "historial de eventos"

    def __str__(self):
        return f"{self.orden} · {self.get_accion_display()} · {self.usuario}"

    ETIQUETAS_DETALLE = {
        "estado": "Estado", "version": "Versión", "archivo": "Archivo", "comentario": "Comentario",
        "motivo": "Motivo", "motivo_anterior": "Motivo resuelto", "asignado": "Asignada a",
        "tipo": "Tipo", "producto": "Producto", "cantidad": "Cantidad", "tecnica": "Técnica",
        "materiales": "Materiales", "fecha_entrega": "Fecha de entrega", "ficha": "Ficha",
    }

    def detalle_legible(self):
        """El detalle en palabras para el historial: «Estado: Pendiente de liberación → En producción»."""
        estados = dict(Orden.Estado.choices)

        def texto(valor):
            return estados.get(valor, valor) if isinstance(valor, str) else valor

        partes = []
        for clave, valor in self.detalle.items():
            if valor in ("", None):
                continue
            if isinstance(valor, dict):
                valor = f"{texto(valor.get('antes')) or '—'} → {texto(valor.get('despues'))}"
            partes.append(f"{self.ETIQUETAS_DETALLE.get(clave, clave.capitalize())}: {texto(valor)}")
        return partes

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionError("Los eventos son de solo inserción.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Los eventos son de solo inserción.")
