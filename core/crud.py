"""
Fábrica de telas CRUD (listar, criar, editar, excluir).

Cada módulo descreve o seu recurso com um `Recurso` e o resto (login obrigatório, escopo por ONG,
mensagens, exclusão só por POST, bloqueio de exclusão com regra de negócio) é feito aqui, uma vez só.
"""

from dataclasses import dataclass, field
from typing import Callable, Optional

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.views.decorators.http import require_POST

from django.conf import settings

from .escopo import eh_admin, somente_admin


@dataclass
class Recurso:
    prefixo: str  # prefixo dos nomes de URL: "animais" -> animais_lista, animais_novo...
    modelo: type
    formulario: type
    queryset: Callable  # (user) -> queryset já filtrado pela ONG
    template_lista: str
    singular: str  # "animal"
    artigo_novo: str = "o"  # "o animal" / "a doação"  (para mensagens: "cadastrado"/"cadastrada")
    eyebrow: str = ""
    titulo_novo: str = "Cadastrar"
    titulo_editar: str = "Editar"
    subtitulo_form: str = ""
    # (request, queryset) -> (queryset filtrado, dict com os valores dos filtros)
    filtrar: Optional[Callable] = None
    # (request, queryset_total, queryset_filtrado) -> dict extra para o template da lista
    contexto: Optional[Callable] = None
    # (objeto) -> texto do motivo de bloqueio, ou None se puder excluir
    bloqueio_exclusao: Optional[Callable] = None
    # (request, formulario) -> valores iniciais do formulário de criação
    inicial: Optional[Callable] = None
    nome_objeto: Callable = str  # texto usado na confirmação de exclusão
    restrito_admin: bool = False
    com_cep: bool = False
    ordenacao: tuple = ()
    extra_form: dict = field(default_factory=dict)

    def url(self, acao, **kw):
        return reverse(f"{self.prefixo}_{acao}", kwargs=kw or None)


def _paginar(request, qs):
    pagina = Paginator(qs, settings.ITENS_POR_PAGINA).get_page(request.GET.get("page"))
    # Mantém os filtros ao trocar de página.
    params = request.GET.copy()
    params.pop("page", None)
    return pagina, params.urlencode()


def criar_views(r: Recurso):
    protecao = [login_required]
    if r.restrito_admin:
        protecao.append(somente_admin)

    def proteger(view):
        for deco in reversed(protecao):
            view = deco(view)
        return view

    def obter_ou_404(request, pk):
        return get_object_or_404(r.queryset(request.user), pk=pk)

    @proteger
    def lista(request):
        total = r.queryset(request.user)
        qs, filtros = (r.filtrar(request, total) if r.filtrar else (total, {}))
        if r.ordenacao:
            qs = qs.order_by(*r.ordenacao)
        elif not qs.ordered:
            # Paginação exige ordem estável (consultas com agregação perdem a ordem padrão do modelo).
            qs = qs.order_by(*(r.modelo._meta.ordering or ["-pk"]))
        pagina, query = _paginar(request, qs)
        contexto = {
            "pagina": pagina,
            "query": query,
            "filtros": filtros,
            "recurso": r,
            "total_filtrado": pagina.paginator.count,
            "eh_admin": eh_admin(request.user),
        }
        if r.contexto:
            contexto.update(r.contexto(request, total, qs))
        # Preenche o valor atual de cada filtro e informa se há algum filtro ligado.
        definicoes = contexto.get("filtros_def") or []
        for definicao in definicoes:
            definicao["valor"] = request.GET.get(definicao["nome"], "").strip()
        contexto["filtro_ativo"] = any(d["valor"] for d in definicoes)
        contexto.setdefault("filtros_ocultos", {})
        contexto["filtros_limpar"] = "&".join(
            f"{k}={v}" for k, v in contexto["filtros_ocultos"].items()
        )
        return render(request, r.template_lista, contexto)

    def _form(request, instancia=None):
        kwargs = {"usuario": request.user, "instance": instancia}
        if request.method == "POST":
            return r.formulario(request.POST, **kwargs)
        inicial = r.inicial(request) if (r.inicial and instancia is None) else None
        return r.formulario(initial=inicial, **kwargs)

    def _renderizar_form(request, form, instancia):
        return render(
            request,
            "crud/form.html",
            {
                "form": form,
                "recurso": r,
                "instancia": instancia,
                "titulo": r.titulo_editar if instancia else r.titulo_novo,
                "voltar": r.url("lista"),
                "com_cep": r.com_cep,
            },
        )

    @proteger
    def novo(request):
        form = _form(request)
        if request.method == "POST" and form.is_valid():
            objeto = form.save()
            messages.success(request, f"{r.singular.capitalize()} “{r.nome_objeto(objeto)}” salvo com sucesso.")
            return redirect(r.url("lista"))
        return _renderizar_form(request, form, None)

    @proteger
    def editar(request, pk):
        objeto = obter_ou_404(request, pk)
        form = _form(request, objeto)
        if request.method == "POST" and form.is_valid():
            form.save()
            messages.success(request, f"{r.singular.capitalize()} atualizado com sucesso.")
            return redirect(r.url("lista"))
        return _renderizar_form(request, form, objeto)

    @proteger
    @require_POST
    def excluir(request, pk):
        objeto = obter_ou_404(request, pk)
        motivo = r.bloqueio_exclusao(objeto) if r.bloqueio_exclusao else None
        if motivo:
            messages.error(request, motivo)
            return redirect(r.url("lista"))
        nome = r.nome_objeto(objeto)
        try:
            objeto.delete()
        except (ProtectedError, IntegrityError):
            messages.error(request, "Não foi possível excluir: existem registros que dependem deste item.")
            return redirect(r.url("lista"))
        messages.success(request, f"{r.singular.capitalize()} “{nome}” excluído com sucesso.")
        return redirect(r.url("lista"))

    return lista, novo, editar, excluir


def urls_do_recurso(r: Recurso, base=""):
    """Gera as 4 rotas do recurso. `base` é o caminho relativo ("produtos/") dentro do include do app."""
    lista, novo, editar, excluir = criar_views(r)
    return [
        path(f"{base}", lista, name=f"{r.prefixo}_lista"),
        path(f"{base}novo/", novo, name=f"{r.prefixo}_novo"),
        path(f"{base}<int:pk>/editar/", editar, name=f"{r.prefixo}_editar"),
        path(f"{base}<int:pk>/excluir/", excluir, name=f"{r.prefixo}_excluir"),
    ]
