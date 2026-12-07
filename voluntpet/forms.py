from django import forms

from core.forms import FormularioBase
from core.validadores import validar_telefone

from .models import Voluntario


class VoluntarioForm(FormularioBase):
    largos = ["habilidades", "observacoes"]
    disponibilidade = forms.MultipleChoiceField(
        label="Disponibilidade",
        choices=Voluntario.DIAS,
        widget=forms.CheckboxSelectMultiple,
        error_messages={"required": "Marque pelo menos um dia de disponibilidade."},
    )

    class Meta:
        model = Voluntario
        fields = [
            "organizacao", "nome", "email", "telefone", "area", "periodo", "status",
            "habilidades", "disponibilidade", "observacoes",
        ]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Nome do voluntário"}),
            "email": forms.EmailInput(attrs={"placeholder": "exemplo@email.com"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(61) 99999-9999", "inputmode": "tel"}),
            "habilidades": forms.Textarea(attrs={"rows": 3, "placeholder": "Ex.: experiência com cães, fotografia, eventos..."}),
            "observacoes": forms.Textarea(attrs={"rows": 2, "placeholder": "Informações adicionais..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["telefone"].validators.append(validar_telefone)

    def clean_disponibilidade(self):
        # Mantém a ordem da semana e descarta qualquer valor fora das opções.
        marcados = set(self.cleaned_data.get("disponibilidade", []))
        return [codigo for codigo, _ in Voluntario.DIAS if codigo in marcados]
