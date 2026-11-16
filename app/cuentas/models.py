from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.db import models


class Rol(models.TextChoices):
    """Roles fijos del sistema (HU06 CA1): los que indicó Kotoduo más el operario.

    Líder de producción: la encargada; asigna cada etapa a un operario (R-05).
    """

    ADMIN = "admin", "Administración"
    LIDER = "lider", "Líder de producción"
    VENTAS = "ventas", "Ventas"
    DISENO = "diseno", "Diseño"
    OPERARIO = "operario", "Operario"


# Rol que trabaja en un área (Producción o Sublimación) y solo avanza órdenes de esa área (cambio C4).
# Diseño no es un área: sube los diseños antes de que la orden pase a producción.
ROLES_CON_AREA = {Rol.OPERARIO}


class UsuarioManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields["rol"] = Rol.ADMIN
        return super().create_superuser(username, email, password, **extra_fields)


class Usuario(AbstractUser):
    """Cuenta nominativa. El rol define los permisos; el área, la cola que ve."""

    rol = models.CharField("rol", max_length=20, choices=Rol.choices)
    area = models.ForeignKey(
        "produccion.Area",
        verbose_name="área",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="usuarios",
        help_text="Obligatoria para Operario.",
    )

    objects = UsuarioManager()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        constraints = [
            models.CheckConstraint(condition=models.Q(rol__in=Rol.values), name="usuario_rol_valido"),
        ]

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def rotulo(self):
        """Nombre para la barra superior; agrega el área o el rol solo si el nombre no lo dice ya."""
        nombre = str(self)
        extra = str(self.area) if self.area_id else self.get_rol_display()
        return nombre if extra.split()[0].lower() in nombre.lower() else f"{nombre} · {extra}"

    def requiere_area(self):
        return self.rol in ROLES_CON_AREA

    def clean(self):
        super().clean()
        if self.requiere_area() and self.area_id is None:
            raise ValidationError({"area": "El operario debe tener un área asignada."})

    def save(self, *args, **kwargs):
        # Solo Administración entra al panel de administración (matriz de permisos).
        self.is_staff = self.is_superuser = self.rol == Rol.ADMIN
        super().save(*args, **kwargs)
