from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.db import models


class Rol(models.TextChoices):
    ADMIN = "admin", "Administración"
    LIDER = "lider", "Líder de producción"
    VENTAS = "ventas", "Ventas"
    DISENO = "diseno", "Diseño"
    OPERARIO = "operario", "Operario"


class UsuarioManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields["rol"] = Rol.ADMIN
        return super().create_superuser(username, email, password, **extra_fields)


class Usuario(AbstractUser):
    rol = models.CharField(max_length=20, choices=Rol.choices)
    area = models.ForeignKey(
        "produccion.Area", null=True, blank=True, on_delete=models.PROTECT,
        related_name="usuarios", verbose_name="área",
    )

    objects = UsuarioManager()

    class Meta:
        verbose_name = "usuario"
        constraints = [models.CheckConstraint(condition=models.Q(rol__in=Rol.values), name="usuario_rol_valido")]

    def __str__(self):
        return self.get_full_name() or self.username

    def clean(self):
        super().clean()
        if self.rol == Rol.OPERARIO and self.area_id is None:
            raise ValidationError({"area": "El operario debe tener un área."})

    def save(self, *args, **kwargs):
        es_admin = self.rol == Rol.ADMIN
        self.is_staff = es_admin
        self.is_superuser = es_admin
        super().save(*args, **kwargs)
