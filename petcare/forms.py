from django import forms

from core.escopo import animais_permitidos
from core.forms import FormularioBase

from .models import RegistroSaude


class RegistroSaudeForm(FormularioBase):
    limites = {"animal": animais_permitidos}
    largos = ["descricao", "observacoes"]

    class Meta:
        model = RegistroSaude
        fields = ["animal", "tipo", "descricao", "data", "data_retorno", "responsavel", "status", "observacoes"]
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "data_retorno": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "descricao": forms.TextInput(attrs={"placeholder": "Ex.: Vacina antirrábica"}),
            "responsavel": forms.TextInput(attrs={"placeholder": "Nome do profissional"}),
            "observacoes": forms.Textarea(attrs={"rows": 3, "placeholder": "Orientações e observações..."}),
        }

    def clean(self):
        dados = super().clean()
        data, retorno = dados.get("data"), dados.get("data_retorno")
        if data and retorno and retorno < data:
            self.add_error("data_retorno", "O próximo cuidado não pode ser antes da data do registro.")
        return dados
