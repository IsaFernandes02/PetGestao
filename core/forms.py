from django import forms
from django.core.exceptions import ValidationError

from organizacoes.models import Organizacao

from .escopo import eh_admin, organizacao_de


class FormularioBase(forms.ModelForm):
    """
    Base dos formulários do sistema.

    * Usuário de ONG: o campo "organização" some e é preenchido com a organização dele.
    * Administrador da plataforma: escolhe a organização.
    * `limites` restringe as listas (animal, lar, produto...) ao que o usuário pode ver,
      e `exigir_mesma_organizacao` impede misturar dados de ONGs diferentes.
    * `largos`: campos que ocupam a linha toda do formulário.
    """

    limites = {}  # {"animal": callable(user) -> queryset}
    largos = []
    exigir_mesma_organizacao = ()  # nomes de campos FK que precisam pertencer à mesma ONG

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario
        self.organizacao_fixa = None

        if "organizacao" in self.fields:
            if eh_admin(usuario):
                self.fields["organizacao"].queryset = Organizacao.objects.order_by("nome")
                self.fields["organizacao"].required = True
                self.fields["organizacao"].empty_label = "Selecione a organização"
            else:
                self.organizacao_fixa = organizacao_de(usuario)
                del self.fields["organizacao"]

        for nome, obter in self.limites.items():
            if nome in self.fields:
                self.fields[nome].queryset = obter(usuario)

        # Django 6.1 ainda não traduz o item vazio dos selects ("- Select an option -").
        for campo in self.fields.values():
            if isinstance(campo, forms.ChoiceField) and not isinstance(campo, forms.ModelChoiceField):
                campo.choices = [(v, "Selecione" if v == "" else r) for v, r in campo.choices]

        self.largos = list(self.largos) + (["organizacao"] if "organizacao" in self.fields else [])

    def _organizacao_efetiva(self):
        if self.organizacao_fixa is not None:
            return self.organizacao_fixa
        return self.cleaned_data.get("organizacao")

    def clean(self):
        dados = super().clean()
        if "organizacao" not in self.fields and self._meta.model and hasattr(self._meta.model, "organizacao"):
            if self.organizacao_fixa is None:
                raise ValidationError("Seu usuário não está vinculado a nenhuma organização.")
        org = self._organizacao_efetiva()
        if org is not None:
            for nome in self.exigir_mesma_organizacao:
                objeto = dados.get(nome)
                if objeto is not None and getattr(objeto, "organizacao_id", org.pk) != org.pk:
                    self.add_error(nome, "Este item pertence a outra organização.")
        return dados

    def save(self, commit=True):
        if self.organizacao_fixa is not None:
            self.instance.organizacao = self.organizacao_fixa
        return super().save(commit=commit)
