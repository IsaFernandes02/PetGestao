from django import forms

from core.forms import FormularioBase

from .models import Animal


class AnimalForm(FormularioBase):
    largos = ["situacao", "observacoes"]

    class Meta:
        model = Animal
        fields = ["organizacao", "nome", "especie", "raca", "sexo", "porte", "idade_meses", "situacao", "observacoes"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Ex.: Mel", "maxlength": 100}),
            "raca": forms.TextInput(attrs={"placeholder": "Ex.: Sem raça definida"}),
            "idade_meses": forms.NumberInput(attrs={"min": 0, "max": 600, "placeholder": "Ex.: 24"}),
            "observacoes": forms.Textarea(attrs={"rows": 3, "placeholder": "Informações adicionais sobre o animal..."}),
        }

    def clean_idade_meses(self):
        idade = self.cleaned_data.get("idade_meses")
        if idade is not None and idade > 600:
            raise forms.ValidationError("Informe uma idade realista (máximo 600 meses).")
        return idade

    def clean_situacao(self):
        """A situação 'Em lar temporário' é controlada pelos acolhimentos (módulo Lar Temporário)."""
        situacao = self.cleaned_data.get("situacao")
        ativo = bool(self.instance.pk) and self.instance.acolhimentos.filter(status="ativo").exists()
        if ativo and situacao != "lar_temporario":
            raise forms.ValidationError(
                "Este animal está em um lar temporário. Finalize o acolhimento para mudar a situação."
            )
        if not ativo and situacao == "lar_temporario":
            raise forms.ValidationError(
                "Para colocar o animal em lar temporário, registre um acolhimento no módulo Lar Temporário."
            )
        return situacao
