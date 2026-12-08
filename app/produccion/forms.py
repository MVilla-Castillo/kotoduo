from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from .models import Orden, TipoTrabajo

MAX_LINEAS = 20
MAX_DATO = 40
MAX_VALOR = 200


def leer_ficha(texto):
    lineas = [linea.strip() for linea in (texto or "").splitlines() if linea.strip()]
    if len(lineas) > MAX_LINEAS:
        raise ValidationError(f"Máximo {MAX_LINEAS} líneas en la ficha.")
    ficha = {}
    for numero, linea in enumerate(lineas, 1):
        dato, separador, valor = linea.partition(":")
        dato, valor = dato.strip(), valor.strip()
        if not separador or not dato:
            raise ValidationError(f"Línea {numero}: use el formato «dato: valor».")
        if not valor:
            raise ValidationError(f"Línea {numero}: complete «{dato}» o borre la línea.")
        if len(dato) > MAX_DATO or len(valor) > MAX_VALOR:
            raise ValidationError(f"Línea {numero}: dato hasta {MAX_DATO} y valor hasta {MAX_VALOR} caracteres.")
        if dato in ficha:
            raise ValidationError(f"Línea {numero}: el dato «{dato}» está repetido.")
        ficha[dato] = valor
    return ficha


def escribir_ficha(ficha):
    return "\n".join(f"{dato}: {valor}" for dato, valor in ficha.items())


class OrdenForm(forms.ModelForm):
    ficha_texto = forms.CharField(
        label="Ficha (tallas, medidas, colores…)",
        required=False,
        widget=forms.Textarea(attrs={"rows": 5, "placeholder": "Tallas: S 10, M 20\nColor: Azul marino"}),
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
        activos_o_el_actual = Q(activo=True) | Q(pk=self.instance.tipo_id)
        self.fields["tipo"].queryset = TipoTrabajo.objects.filter(activos_o_el_actual)
        self.fields["tipo"].empty_label = "Elija un tipo de trabajo"
        if self.instance.pk:
            self.initial["ficha_texto"] = escribir_ficha(self.instance.ficha)
            if self.instance.estado != Orden.Estado.ESPERANDO_DISENO:
                self.fields["tipo"].disabled = True

    def clean_fecha_entrega(self):
        fecha = self.cleaned_data["fecha_entrega"]
        if fecha < timezone.localdate() and fecha != self.instance.fecha_entrega:
            raise ValidationError("La fecha de entrega no puede ser anterior a hoy.")
        return fecha

    def clean_ficha_texto(self):
        return leer_ficha(self.cleaned_data["ficha_texto"])

    def datos(self):
        datos = {campo: self.cleaned_data[campo] for campo in self.Meta.fields}
        datos["ficha"] = self.cleaned_data["ficha_texto"]
        return datos
