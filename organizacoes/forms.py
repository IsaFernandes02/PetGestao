from django import forms

from core.enderecos import limpar_endereco, preparar_endereco
from core.validadores import validar_cnpj, validar_telefone

from .models import Organizacao


class OrganizacaoForm(forms.ModelForm):
    """Dados da ONG. Usado pelo administrador da plataforma e pelo responsável no perfil."""

    largos = ["nome", "email", "rua"]

    class Meta:
        model = Organizacao
        fields = ["nome", "tipo", "cnpj", "email", "telefone", "cep", "rua", "numero", "bairro", "cidade", "estado"]

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario
        self.fields["cnpj"].validators.append(validar_cnpj)
        self.fields["cnpj"].widget.attrs["placeholder"] = "00.000.000/0000-00"
        self.fields["telefone"].validators.append(validar_telefone)
        self.fields["telefone"].widget.attrs["placeholder"] = "(61) 99999-9999"
        preparar_endereco(self)

    def clean(self):
        return limpar_endereco(super().clean())
