from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from core.enderecos import limpar_endereco, preparar_endereco
from core.validadores import validar_cnpj, validar_telefone
from organizacoes.models import Organizacao

Usuario = get_user_model()

MSG_TERMOS = "É preciso aceitar os termos de uso e a política de privacidade."


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="E-mail",
        widget=forms.TextInput(attrs={"placeholder": "Digite seu e-mail", "autocomplete": "username", "autofocus": True}),
    )
    password = forms.CharField(
        label="Senha",
        strip=False,
        widget=forms.PasswordInput(attrs={"placeholder": "Digite sua senha", "autocomplete": "current-password"}),
    )
    lembrar = forms.BooleanField(label="Lembrar de mim", required=False)
    error_messages = {
        "invalid_login": "E-mail ou senha incorretos. Verifique os dados e tente novamente.",
        "inactive": "Esta conta está desativada.",
    }


def _email_em_uso(email, ignorar_id=None):
    qs = Usuario.objects.filter(email__iexact=email) | Usuario.objects.filter(username__iexact=email)
    if ignorar_id:
        qs = qs.exclude(pk=ignorar_id)
    return qs.exists()


class _SenhaMixin(forms.Form):
    senha = forms.CharField(
        label="Senha",
        strip=False,
        min_length=8,
        widget=forms.PasswordInput(attrs={"placeholder": "Mínimo de 8 caracteres", "autocomplete": "new-password"}),
    )
    confirmar_senha = forms.CharField(
        label="Confirmar senha",
        strip=False,
        widget=forms.PasswordInput(attrs={"placeholder": "Digite a senha novamente", "autocomplete": "new-password"}),
    )

    def validar_senhas(self, dados, nome, email):
        senha, confirmar = dados.get("senha"), dados.get("confirmar_senha")
        if senha and confirmar and senha != confirmar:
            self.add_error("confirmar_senha", "As senhas informadas não são iguais.")
        elif senha:
            try:
                validate_password(senha, user=Usuario(username=email or "", email=email or "", first_name=nome or ""))
            except ValidationError as erro:
                self.add_error("senha", erro)


class ContaAdminForm(_SenhaMixin):
    """Conta da pessoa responsável pela ONG (primeiro usuário da organização)."""

    nome = forms.CharField(label="Nome completo", max_length=120, widget=forms.TextInput(attrs={"placeholder": "Nome do responsável"}))
    email = forms.EmailField(label="E-mail de acesso", max_length=150, widget=forms.EmailInput(attrs={"placeholder": "seuemail@exemplo.com"}))

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if _email_em_uso(email):
            raise ValidationError("Já existe uma conta com este e-mail.")
        return email

    def clean(self):
        dados = super().clean()
        self.validar_senhas(dados, dados.get("nome"), dados.get("email"))
        return dados


class OrganizacaoCadastroForm(forms.ModelForm):
    class Meta:
        model = Organizacao
        fields = ["nome", "tipo", "cnpj", "email", "telefone", "cep", "rua", "numero", "bairro", "cidade", "estado"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Nome da ONG ou instituição"}),
            "email": forms.EmailInput(attrs={"placeholder": "contato@ong.com.br"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(61) 99999-9999", "inputmode": "tel"}),
            "cnpj": forms.TextInput(attrs={"placeholder": "00.000.000/0000-00"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        self.fields["email"].label = "E-mail institucional"
        self.fields["telefone"].required = True
        self.fields["telefone"].label = "Telefone da organização"
        self.fields["telefone"].validators.append(validar_telefone)
        self.fields["cnpj"].validators.append(validar_cnpj)
        self.fields["cnpj"].help_text = "Opcional para organizações sem CNPJ."
        preparar_endereco(self, prefixo="")

    def clean(self):
        return limpar_endereco(super().clean())


class ConviteForm(_SenhaMixin):
    """Cadastro de colaborador: entra numa ONG existente com o código de convite."""

    codigo = forms.CharField(
        label="Código de convite",
        max_length=20,
        widget=forms.TextInput(attrs={"placeholder": "Digite seu código de convite", "autocomplete": "off", "style": "text-transform:uppercase"}),
    )
    nome = forms.CharField(label="Nome completo", max_length=120, widget=forms.TextInput(attrs={"placeholder": "Seu nome completo"}))
    email = forms.EmailField(label="E-mail", max_length=150, widget=forms.EmailInput(attrs={"placeholder": "seuemail@exemplo.com"}))
    field_order = ["codigo", "nome", "email", "senha", "confirmar_senha"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if _email_em_uso(email):
            raise ValidationError("Já existe uma conta com este e-mail.")
        return email

    def clean_codigo(self):
        codigo = self.cleaned_data["codigo"].strip().upper()
        org = Organizacao.objects.filter(codigo_convite=codigo).first()
        if org is None:
            raise ValidationError("Código de convite inválido. Confira com o administrador da ONG.")
        self.organizacao = org
        return codigo

    def clean(self):
        dados = super().clean()
        self.validar_senhas(dados, dados.get("nome"), dados.get("email"))
        return dados


class DadosPessoaisForm(forms.Form):
    nome = forms.CharField(label="Nome completo", max_length=120, widget=forms.TextInput(attrs={"placeholder": "Digite seu nome completo"}))
    email = forms.EmailField(label="E-mail", max_length=150, widget=forms.EmailInput(attrs={"placeholder": "seuemail@email.com"}))
    telefone = forms.CharField(
        label="Telefone", max_length=20, required=False, validators=[validar_telefone],
        widget=forms.TextInput(attrs={"placeholder": "(00) 00000-0000", "inputmode": "tel"}),
    )

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if _email_em_uso(email, ignorar_id=self.usuario.pk):
            raise ValidationError("Já existe uma conta com este e-mail.")
        return email
