from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from core.enderecos import limpar_endereco, preparar_endereco
from core.escopo import animais_permitidos, lares_permitidos
from core.forms import FormularioBase
from core.validadores import validar_telefone

from .models import Acolhimento, LarTemporario
from .regras import validar_acolhimento


class LarTemporarioForm(FormularioBase):
    largos = ["status", "observacoes"]

    class Meta:
        model = LarTemporario
        fields = [
            "organizacao", "responsavel", "telefone", "email", "cep", "rua", "numero", "bairro", "cidade", "estado",
            "capacidade", "tipo_animais", "status", "observacoes",
        ]
        widgets = {
            "responsavel": forms.TextInput(attrs={"placeholder": "Nome completo"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(61) 99999-9999", "inputmode": "tel"}),
            "email": forms.EmailInput(attrs={"placeholder": "exemplo@email.com"}),
            "capacidade": forms.NumberInput(attrs={"min": 1, "max": 100}),
            "observacoes": forms.Textarea(attrs={"rows": 3, "placeholder": "Informações sobre o espaço e condições de acolhimento..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["telefone"].validators.append(validar_telefone)
        self.fields["capacidade"].min_value = 1
        preparar_endereco(self)

    def clean_capacidade(self):
        capacidade = self.cleaned_data.get("capacidade")
        if capacidade is None:
            return capacidade
        if capacidade < 1 or capacidade > 100:
            raise ValidationError("A capacidade deve ficar entre 1 e 100 animais.")
        if self.instance.pk:
            ocupados = self.instance.acolhimentos.filter(status="ativo").count()
            if capacidade < ocupados:
                raise ValidationError(f"Este lar já acolhe {ocupados} animal(is). A capacidade não pode ser menor.")
        return capacidade

    def clean_status(self):
        status = self.cleaned_data.get("status")
        if status == "inativo" and self.instance.pk and self.instance.acolhimentos.filter(status="ativo").exists():
            raise ValidationError("Este lar tem animais acolhidos. Finalize os acolhimentos antes de inativá-lo.")
        return status

    def clean(self):
        return limpar_endereco(super().clean())


class AcolhimentoForm(FormularioBase):
    limites = {"animal": animais_permitidos, "lar": lares_permitidos}
    largos = ["animal", "lar", "status", "observacoes"]

    class Meta:
        model = Acolhimento
        fields = ["animal", "lar", "data_entrada", "previsao_saida", "status", "observacoes"]
        widgets = {
            "data_entrada": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "previsao_saida": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "observacoes": forms.Textarea(attrs={"rows": 3, "placeholder": "Informações sobre o acolhimento..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["animal"].empty_label = "Selecione o animal"
        self.fields["lar"].empty_label = "Selecione o lar"
        self.fields["lar"].label_from_instance = lambda lar: f"{lar.responsavel} — {lar.vagas} vaga(s)"

    def clean(self):
        dados = super().clean()
        try:
            validar_acolhimento(
                dados.get("animal"), dados.get("lar"), dados.get("status"),
                dados.get("data_entrada"), dados.get("previsao_saida"), self.instance,
            )
        except ValidationError as erro:
            self.add_error(None, erro)
        return dados


def data_hoje():
    return timezone.localdate()
