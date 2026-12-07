from django.contrib import messages
from django.contrib.auth import get_user_model, login as fazer_login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from core.escopo import eh_admin, perfil_de
from organizacoes.forms import OrganizacaoForm

from .dashboard import montar_dashboard
from .forms import (
    MSG_TERMOS,
    ContaAdminForm,
    ConviteForm,
    DadosPessoaisForm,
    LoginForm,
    OrganizacaoCadastroForm,
)
from .models import Perfil

Usuario = get_user_model()


def landing(request):
    return render(request, "landing.html")


class EntrarView(LoginView):
    form_class = LoginForm
    template_name = "registration/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        resposta = super().form_valid(form)
        # Sem "lembrar de mim", a sessão termina ao fechar o navegador.
        if not form.cleaned_data.get("lembrar"):
            self.request.session.set_expiry(0)
        return resposta


def _ip(request):
    return request.META.get("REMOTE_ADDR", "?")


def _convite_bloqueado(request):
    return cache.get(f"convite:{_ip(request)}", 0) >= 10


def _registrar_erro_convite(request):
    chave = f"convite:{_ip(request)}"
    cache.add(chave, 0, timeout=600)
    try:
        cache.incr(chave)
    except ValueError:
        pass


def _criar_usuario(nome, email, senha):
    return Usuario.objects.create_user(username=email, email=email, password=senha, first_name=nome[:150])


@require_http_methods(["GET", "POST"])
def cadastro(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    modo = request.POST.get("modo") or request.GET.get("tipo") or "ong"
    modo = "colaborador" if modo == "colaborador" else "ong"
    termos_erro = False

    form_org = OrganizacaoCadastroForm(prefix="org")
    form_conta = ContaAdminForm(prefix="adm")
    form_convite = ConviteForm(prefix="col")

    if request.method == "POST":
        aceitou = request.POST.get("termos") == "on"
        if modo == "ong":
            form_org = OrganizacaoCadastroForm(request.POST, prefix="org")
            form_conta = ContaAdminForm(request.POST, prefix="adm")
            validos = form_org.is_valid() & form_conta.is_valid()  # & valida os dois, para mostrar todos os erros
            if validos and aceitou:
                with transaction.atomic():
                    org = form_org.save()
                    dados = form_conta.cleaned_data
                    usuario = _criar_usuario(dados["nome"], dados["email"], dados["senha"])
                    Perfil.objects.create(usuario=usuario, tipo="ong", organizacao=org, responsavel=True)
                messages.success(request, "Cadastro realizado! Entre com o e-mail e a senha que você acabou de criar.")
                return redirect("login")
        else:
            if _convite_bloqueado(request):
                messages.error(request, "Muitas tentativas com código inválido. Aguarde alguns minutos.")
                form_convite = ConviteForm(request.POST, prefix="col")
            else:
                form_convite = ConviteForm(request.POST, prefix="col")
                if form_convite.is_valid() and aceitou:
                    with transaction.atomic():
                        dados = form_convite.cleaned_data
                        usuario = _criar_usuario(dados["nome"], dados["email"], dados["senha"])
                        Perfil.objects.create(
                            usuario=usuario, tipo="ong", organizacao=form_convite.organizacao, responsavel=False
                        )
                    messages.success(request, "Cadastro realizado! Entre com o e-mail e a senha que você acabou de criar.")
                    return redirect("login")
                if "codigo" in form_convite.errors:
                    _registrar_erro_convite(request)
        termos_erro = not aceitou

    return render(
        request,
        "cadastro.html",
        {
            "modo": modo,
            "form_org": form_org,
            "form_conta": form_conta,
            "form_convite": form_convite,
            "termos_erro": termos_erro,
            "msg_termos": MSG_TERMOS,
        },
    )


@login_required
def dashboard(request):
    periodo = request.GET.get("periodo", "month")
    return render(request, "dashboard.html", montar_dashboard(request.user, periodo))


# ------------------------------------------------------------------------------ Perfil

def _colaboradores(org):
    if org is None:
        return []
    return list(
        Perfil.objects.filter(organizacao=org).select_related("usuario").order_by("-responsavel", "usuario__first_name")
    )


@login_required
@require_http_methods(["GET", "POST"])
def perfil(request):
    user = request.user
    meu = perfil_de(user)
    org = meu.organizacao if meu is not None else None
    responsavel = bool(meu is not None and meu.responsavel)
    pode_editar_org = org is not None and (responsavel or eh_admin(user))

    form_dados = DadosPessoaisForm(
        usuario=user,
        initial={"nome": user.get_full_name() or user.username, "email": user.email, "telefone": meu.telefone if meu else ""},
        prefix="dados",
    )
    form_org = OrganizacaoForm(instance=org, usuario=user, prefix="org") if org is not None else None
    form_senha = PasswordChangeForm(user, prefix="senha")
    if form_org is not None and not pode_editar_org:
        for campo in form_org.fields.values():
            campo.disabled = True

    if request.method == "POST":
        acao = request.POST.get("acao", "")

        if acao == "dados":
            form_dados = DadosPessoaisForm(request.POST, usuario=user, prefix="dados")
            if form_dados.is_valid():
                d = form_dados.cleaned_data
                if user.username.lower() == (user.email or "").lower():
                    user.username = d["email"]  # o e-mail é o login; mantém os dois iguais
                user.email = d["email"]
                user.first_name = d["nome"][:150]
                user.last_name = ""
                user.save()
                if meu is not None:
                    meu.telefone = d["telefone"]
                    meu.save(update_fields=["telefone"])
                messages.success(request, "Dados pessoais atualizados.")
                return redirect("perfil")

        elif acao == "organizacao":
            if not pode_editar_org:
                return HttpResponseForbidden("Sem permissão para editar a organização.")
            form_org = OrganizacaoForm(request.POST, instance=org, usuario=user, prefix="org")
            if form_org.is_valid():
                form_org.save()
                messages.success(request, "Dados da organização atualizados.")
                return redirect("perfil")

        elif acao == "senha":
            form_senha = PasswordChangeForm(user, request.POST, prefix="senha")
            if form_senha.is_valid():
                usuario = form_senha.save()
                update_session_auth_hash(request, usuario)  # mantém o usuário logado
                messages.success(request, "Sua senha foi alterada com sucesso!")
                return redirect("perfil")

        elif acao == "renovar_convite":
            if not (responsavel and org is not None):
                return HttpResponseForbidden("Somente o responsável pela ONG pode renovar o convite.")
            org.renovar_convite()
            messages.success(request, "Novo código de convite gerado. O código antigo deixou de valer.")
            return redirect("perfil")

        elif acao == "remover_colaborador":
            if not (responsavel and org is not None):
                return HttpResponseForbidden("Somente o responsável pela ONG pode remover colaboradores.")
            alvo = get_object_or_404(Perfil, pk=request.POST.get("perfil_id"), organizacao=org)
            if alvo.pk == meu.pk or alvo.responsavel:
                messages.error(request, "O responsável pela ONG não pode ser removido.")
            else:
                alvo.usuario.is_active = False
                alvo.usuario.save(update_fields=["is_active"])
                messages.success(request, f"O acesso de {alvo.usuario.get_full_name() or alvo.usuario.username} foi removido.")
            return redirect("perfil")

        else:
            return HttpResponseForbidden("Ação inválida.")

        messages.error(request, "Não foi possível salvar. Revise os campos destacados.")

    return render(
        request,
        "perfil.html",
        {
            "meu": meu,
            "organizacao": org,
            "responsavel": responsavel,
            "pode_editar_org": pode_editar_org,
            "form_dados": form_dados,
            "form_org": form_org,
            "form_senha": form_senha,
            "colaboradores": _colaboradores(org) if responsavel else [],
            "papel": "Administrador da plataforma" if eh_admin(user) else ("Administrador da ONG" if responsavel else "Colaborador"),
        },
    )
