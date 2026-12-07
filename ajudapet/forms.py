from django import forms
from django.core.exceptions import ValidationError

from core.escopo import doadores_permitidos, produtos_permitidos
from core.forms import FormularioBase
from core.validadores import validar_telefone

from .models import Doador, Movimentacao, Produto


class DoadorForm(FormularioBase):
    largos = ["nome"]

    class Meta:
        model = Doador
        fields = ["organizacao", "nome", "telefone", "email"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Nome da pessoa ou instituição"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(61) 99999-9999", "inputmode": "tel"}),
            "email": forms.EmailInput(attrs={"placeholder": "exemplo@email.com"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["telefone"].validators.append(validar_telefone)


class ProdutoForm(FormularioBase):
    largos = ["nome", "observacoes"]

    class Meta:
        model = Produto
        fields = ["organizacao", "nome", "categoria", "unidade", "estoque_minimo", "observacoes"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Ex.: Ração para cães"}),
            "estoque_minimo": forms.NumberInput(attrs={"min": 0}),
            "observacoes": forms.Textarea(attrs={"rows": 3, "placeholder": "Informações adicionais sobre o produto..."}),
        }


class MovimentacaoForm(FormularioBase):
    limites = {"produto": produtos_permitidos, "doador": doadores_permitidos}
    largos = ["produto", "observacao"]

    class Meta:
        model = Movimentacao
        fields = ["produto", "tipo", "quantidade", "data", "doador", "observacao"]
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "quantidade": forms.NumberInput(attrs={"min": 1}),
            "observacao": forms.TextInput(attrs={"placeholder": "Ex.: Doação recebida pela ONG"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["produto"].empty_label = "Selecione o produto"
        self.fields["doador"].empty_label = "Sem doador"
        self.fields["doador"].help_text = "Opcional. Só vale para entradas."

    def clean(self):
        dados = super().clean()
        produto, tipo, qtd = dados.get("produto"), dados.get("tipo"), dados.get("quantidade")
        doador = dados.get("doador")
        if produto is None or tipo is None or qtd is None:
            return dados

        if doador is not None:
            if tipo == "saida":
                self.add_error("doador", "Doador só pode ser informado em entradas.")
            elif doador.organizacao_id != produto.organizacao_id:
                self.add_error("doador", "Este doador pertence a outra organização.")

        # Saldo do produto sem contar esta movimentação (importante ao editar).
        saldo = produto.saldo(excluindo=self.instance)
        novo = saldo + qtd if tipo == "entrada" else saldo - qtd
        if novo < 0:
            if tipo == "saida":
                self.add_error("quantidade", f"Saldo insuficiente: o estoque atual é de {saldo}.")
            else:
                self.add_error("quantidade", "Esta alteração deixaria o estoque negativo.")

        # Se o produto foi trocado numa edição, o produto antigo não pode ficar negativo.
        if self.instance.pk and self.instance.produto_id != produto.pk:
            antigo = Produto.objects.get(pk=self.instance.produto_id)
            if antigo.saldo(excluindo=self.instance) < 0:
                self.add_error("produto", "Mover esta movimentação deixaria o estoque do produto anterior negativo.")
        return dados
