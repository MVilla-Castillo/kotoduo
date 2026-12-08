from django import forms
from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError

from cuentas.models import Rol, Usuario
from produccion.models import Area, Etapa, TipoTrabajo


class UsuarioForm(forms.ModelForm):
    clave = forms.CharField(
        label="Contraseña",
        required=False,
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Al menos 8 caracteres, que no sean solo números ni se parezcan al usuario.",
    )

    class Meta:
        model = Usuario
        fields = ["username", "first_name", "last_name", "rol", "area", "is_active"]

    def __init__(self, *args, editor, **kwargs):
        super().__init__(*args, **kwargs)
        self.editor = editor
        self.fields["area"].help_text = "Obligatoria para operarios."
        if self.instance.pk:
            self.fields["clave"].help_text = "Déjela en blanco para no cambiarla."
        else:
            self.fields["clave"].required = True

    def clean_clave(self):
        clave = self.cleaned_data["clave"]
        if clave:
            usuario = Usuario(
                username=self.cleaned_data.get("username", ""),
                first_name=self.cleaned_data.get("first_name", ""),
                last_name=self.cleaned_data.get("last_name", ""),
            )
            password_validation.validate_password(clave, usuario)
        return clave

    def clean(self):
        datos = super().clean()
        es_su_cuenta = self.instance.pk == self.editor.pk
        if es_su_cuenta and (datos.get("rol") != Rol.ADMIN or not datos.get("is_active")):
            raise ValidationError("No puede quitarse el rol de Administración ni desactivar su propia cuenta.")
        return datos

    def save(self):
        usuario = super().save(commit=False)
        if self.cleaned_data["clave"]:
            usuario.set_password(self.cleaned_data["clave"])
        usuario.save()
        return usuario


class AreaForm(forms.ModelForm):
    class Meta:
        model = Area
        fields = ["nombre"]


class TipoTrabajoForm(forms.ModelForm):
    class Meta:
        model = TipoTrabajo
        fields = ["nombre", "activo", "tecnica", "datos_ficha"]
        widgets = {"datos_ficha": forms.Textarea(attrs={"rows": 4, "placeholder": "Tallas\nColor"})}
        help_texts = {
            "activo": "Los tipos inactivos no aparecen al registrar una orden.",
            "tecnica": "Se propone al registrar una orden de este tipo.",
            "datos_ficha": "Un dato por línea. Se proponen en la ficha al registrar una orden de este tipo.",
        }


EtapasFormSet = forms.inlineformset_factory(
    TipoTrabajo, Etapa, fields=["nombre", "area"], extra=4, min_num=1, validate_min=True, can_delete=False,
)
