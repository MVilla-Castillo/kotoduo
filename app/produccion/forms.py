from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Orden, TipoTrabajo

MAX_LINEAS_FICHA, MAX_DATO, MAX_VALOR = 20, 40, 200


def interpretar_ficha(texto):
    """Convierte líneas "dato: valor" en un dict (ficha semiestructurada, SEG-06)."""
    lineas = [linea.strip() for linea in (texto or "").splitlines() if linea.strip()]
    if len(lineas) > MAX_LINEAS_FICHA:
        raise ValidationError(f"Máximo {MAX_LINEAS_FICHA} líneas en la ficha.")
    ficha = {}
    for n, linea in enumerate(lineas, 1):
        dato, sep, valor = linea.partition(":")
        dato, valor = dato.strip(), valor.strip()
        if not sep or not dato or not valor:
            raise ValidationError(f"Línea {n}: use el formato «dato: valor».")
        if len(dato) > MAX_DATO or len(valor) > MAX_VALOR:
            raise ValidationError(f"Línea {n}: dato hasta {MAX_DATO} y valor hasta {MAX_VALOR} caracteres.")
        if dato in ficha:
            raise ValidationError(f"Línea {n}: el dato «{dato}» está repetido.")
        ficha[dato] = valor
    return ficha


def formatear_ficha(ficha):
    """Convierte el dict de la ficha en líneas «dato: valor» para el formulario."""
    return "\n".join(f"{k}: {v}" for k, v in (ficha or {}).items())


class OrdenForm(forms.ModelForm):
    """Ficha de producción (HU01). Sin precios ni contactos por diseño (HU01 CA3)."""

    ficha_texto = forms.CharField(
        label="Ficha (tallas, medidas, colores…)",
        required=False,
        widget=forms.Textarea(attrs={"rows": 5, "placeholder": "Tallas: S 10, M 20, L 15\nColor: Azul marino"}),
        help_text="Una línea por dato, con el formato «dato: valor».",
    )

    class Meta:
        model = Orden
        fields = ["tipo", "producto", "cantidad", "tecnica", "materiales", "fecha_entrega"]
        widgets = {
            "fecha_entrega": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "materiales": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tipo"].queryset = TipoTrabajo.objects.filter(activo=True)
        self.fields["tipo"].empty_label = "Elige el tipo de trabajo"
        if self.instance and self.instance.pk:
            self.fields["ficha_texto"].initial = formatear_ficha(self.instance.ficha)
            if self.instance.estado != Orden.Estado.PENDIENTE_LIBERACION:
                self.fields["tipo"].disabled = True
                self.fields["tipo"].help_text = "No se puede cambiar el tipo de trabajo una vez liberada la orden."

    def clean_fecha_entrega(self):
        fecha = self.cleaned_data["fecha_entrega"]
        fecha_original = self.instance.fecha_entrega if self.instance and self.instance.pk else None
        if fecha < timezone.localdate() and fecha != fecha_original:
            raise ValidationError("La fecha de entrega no puede ser anterior a hoy.")
        return fecha

    def clean_ficha_texto(self):
        return interpretar_ficha(self.cleaned_data.get("ficha_texto"))

    def datos(self):
        d = {campo: self.cleaned_data[campo] for campo in self.Meta.fields}
        d["ficha"] = self.cleaned_data["ficha_texto"]
        return d
