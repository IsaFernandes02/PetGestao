from django.db.models import Count, Sum
from django.urls import reverse
from django.utils import timezone

from core.crud import Recurso
from core.escopo import doadores_permitidos, movimentacoes_permitidas, produtos_permitidos
from core.listagem import busca, valido

from .forms import DoadorForm, MovimentacaoForm, ProdutoForm
from .models import Doador, Movimentacao, Produto


def _abas(ativa):
    return [
        {"url": reverse("ajudapet_produtos_lista"), "rotulo": "Estoque", "icone": "package", "ativa": ativa == "produtos"},
        {"url": reverse("ajudapet_movimentacoes_lista"), "rotulo": "Doações e movimentações", "icone": "hand-heart", "ativa": ativa == "movimentacoes"},
        {"url": reverse("ajudapet_doadores_lista"), "rotulo": "Doadores", "icone": "users", "ativa": ativa == "doadores"},
    ]


def _stats(user):
    produtos = list(produtos_permitidos(user).com_saldo())
    entradas = movimentacoes_permitidas(user).filter(tipo="entrada")
    return [
        {"icone": "hand-heart", "cor": "blue", "rotulo": "Doações recebidas", "valor": entradas.count()},
        {"icone": "package-check", "cor": "green", "rotulo": "Itens cadastrados", "valor": len(produtos)},
        {"icone": "triangle-alert", "cor": "orange", "rotulo": "Estoque baixo", "valor": sum(1 for p in produtos if p.estoque_baixo)},
        {"icone": "boxes", "cor": "purple", "rotulo": "Categorias em uso", "valor": len({p.categoria for p in produtos})},
    ]


def _base_contexto(request, aba):
    return {
        "classe_pagina": "help-container",
        "classe_painel": "help-panel",
        "classe_tabela": "help-table",
        "prefixo_aba": "help",
        "abas": _abas(aba),
        "stats": _stats(request.user),
    }


# ------------------------------------------------------------------------ Estoque

def _produtos_qs(user):
    return produtos_permitidos(user).com_saldo()


def _filtrar_produtos(request, qs):
    q = request.GET.get("q", "")
    categoria = valido(request.GET.get("categoria", ""), Produto.CATEGORIAS)
    situacao = valido(request.GET.get("situacao", ""), [("normal", ""), ("baixo", "")])
    qs = busca(qs, q, "nome")
    if categoria:
        qs = qs.filter(categoria=categoria)
    if situacao:
        from django.db.models import F, Value
        from django.db.models.functions import Coalesce

        qs = qs.annotate(saldo_filtro=Coalesce("saldo_calc", Value(0)))
        qs = qs.filter(saldo_filtro__lte=F("estoque_minimo")) if situacao == "baixo" else qs.filter(saldo_filtro__gt=F("estoque_minimo"))
    return qs, {"q": q, "categoria": categoria, "situacao": situacao}


def _contexto_produtos(request, total, qs):
    contexto = _base_contexto(request, "produtos")
    contexto.update(
        {
            "cab": {
                "eyebrow": "APOIO E RECURSOS",
                "titulo": "AjudaPet",
                "subtitulo": "Gerencie as doações recebidas e acompanhe os recursos da organização.",
                "acao": "Cadastrar produto",
            },
            "painel": {"titulo": "Controle de estoque", "subtitulo": "Acompanhe a quantidade disponível de cada produto.", "contagem": "produto,produtos"},
            "filtros_def": [
                {"nome": "q", "tipo": "busca", "rotulo": "Buscar produto..."},
                {"nome": "categoria", "tipo": "select", "rotulo": "Todas as categorias", "opcoes": Produto.CATEGORIAS},
                {"nome": "situacao", "tipo": "select", "rotulo": "Todo o estoque", "opcoes": [("normal", "Estoque normal"), ("baixo", "Estoque baixo")]},
            ],
            "alerta_estoque": any(p.estoque_baixo for p in total),
            "vazio": {"icone": "package-open", "titulo": "Nenhum produto encontrado", "texto": "Cadastre o primeiro item do estoque."},
        }
    )
    return contexto


recurso_produtos = Recurso(
    prefixo="ajudapet_produtos",
    modelo=Produto,
    formulario=ProdutoForm,
    queryset=_produtos_qs,
    template_lista="ajudapet/produtos_lista.html",
    singular="produto",
    eyebrow="AJUDAPET",
    titulo_novo="Cadastrar produto",
    titulo_editar="Editar produto",
    subtitulo_form="Informe os dados do produto ou material.",
    filtrar=_filtrar_produtos,
    contexto=_contexto_produtos,
    bloqueio_exclusao=lambda p: (
        "Este produto tem movimentações registradas e não pode ser excluído." if p.movimentacoes.exists() else None
    ),
)


# -------------------------------------------------------------------- Movimentações

def _filtrar_movimentacoes(request, qs):
    q = request.GET.get("q", "")
    tipo = valido(request.GET.get("tipo", ""), Movimentacao.TIPOS)
    qs = busca(qs, q, "produto__nome", "doador__nome", "observacao")
    if tipo:
        qs = qs.filter(tipo=tipo)
    return qs, {"q": q, "tipo": tipo}


def _contexto_movimentacoes(request, total, qs):
    contexto = _base_contexto(request, "movimentacoes")
    contexto.update(
        {
            "cab": {
                "eyebrow": "APOIO E RECURSOS",
                "titulo": "AjudaPet",
                "subtitulo": "Gerencie as doações recebidas e acompanhe os recursos da organização.",
                "acao": "Registrar movimentação",
            },
            "painel": {"titulo": "Doações e movimentações", "subtitulo": "Entradas (doações) e saídas do estoque.", "contagem": "movimentação,movimentações"},
            "filtros_def": [
                {"nome": "q", "tipo": "busca", "rotulo": "Buscar por produto ou doador..."},
                {"nome": "tipo", "tipo": "select", "rotulo": "Entradas e saídas", "opcoes": Movimentacao.TIPOS},
            ],
            "vazio": {"icone": "hand-heart", "titulo": "Nenhuma movimentação encontrada", "texto": "Registre a primeira doação ou saída."},
        }
    )
    return contexto


def _bloqueio_movimentacao(mov):
    """Excluir uma entrada pode deixar o saldo negativo (se já houve saídas que dependiam dela)."""
    if mov.tipo == "entrada" and mov.produto.saldo(excluindo=mov) < 0:
        return "Não é possível excluir esta entrada: o estoque ficaria negativo por causa das saídas já registradas."
    return None


recurso_movimentacoes = Recurso(
    prefixo="ajudapet_movimentacoes",
    modelo=Movimentacao,
    formulario=MovimentacaoForm,
    queryset=movimentacoes_permitidas,
    template_lista="ajudapet/movimentacoes_lista.html",
    singular="movimentação",
    eyebrow="AJUDAPET",
    titulo_novo="Registrar movimentação",
    titulo_editar="Editar movimentação",
    subtitulo_form="Registre a entrada (doação) ou a saída de um produto.",
    filtrar=_filtrar_movimentacoes,
    contexto=_contexto_movimentacoes,
    bloqueio_exclusao=_bloqueio_movimentacao,
    inicial=lambda request: {"data": timezone.localdate()},
    nome_objeto=lambda m: f"{m.get_tipo_display()} de {m.produto.nome}",
)


# ------------------------------------------------------------------------ Doadores

def _doadores_qs(user):
    return doadores_permitidos(user).annotate(n_doacoes=Count("doacoes"), total_doado=Sum("doacoes__quantidade"))


def _filtrar_doadores(request, qs):
    q = request.GET.get("q", "")
    return busca(qs, q, "nome", "email", "telefone"), {"q": q}


def _contexto_doadores(request, total, qs):
    contexto = _base_contexto(request, "doadores")
    contexto.update(
        {
            "cab": {
                "eyebrow": "APOIO E RECURSOS",
                "titulo": "AjudaPet",
                "subtitulo": "Gerencie as doações recebidas e acompanhe os recursos da organização.",
                "acao": "Cadastrar doador",
            },
            "painel": {"titulo": "Doadores", "subtitulo": "Pessoas e instituições que apoiam a organização.", "contagem": "doador,doadores"},
            "filtros_def": [{"nome": "q", "tipo": "busca", "rotulo": "Buscar por nome ou contato..."}],
            "vazio": {"icone": "users", "titulo": "Nenhum doador encontrado", "texto": "Cadastre o primeiro doador."},
        }
    )
    return contexto


recurso_doadores = Recurso(
    prefixo="ajudapet_doadores",
    modelo=Doador,
    formulario=DoadorForm,
    queryset=_doadores_qs,
    template_lista="ajudapet/doadores_lista.html",
    singular="doador",
    eyebrow="AJUDAPET",
    titulo_novo="Cadastrar doador",
    titulo_editar="Editar doador",
    subtitulo_form="Informe os dados de quem doa para a organização.",
    filtrar=_filtrar_doadores,
    contexto=_contexto_doadores,
)
