from django.db.models import F, Sum
from django.urls import reverse
from django.utils import timezone

from core.crud import Recurso
from core.escopo import acolhimentos_permitidos, lares_permitidos
from core.listagem import busca, valido

from .forms import AcolhimentoForm, LarTemporarioForm, data_hoje
from .models import Acolhimento, LarTemporario
from .regras import motivo_bloqueio_exclusao_lar

SITUACOES_LAR = [("disponivel", "Disponível"), ("ocupado", "Ocupado"), ("inativo", "Inativo")]


lares_com_ocupacao = lares_permitidos


def _abas(ativa):
    return [
        {"url": reverse("lares_lista"), "rotulo": "Lares temporários", "icone": "house", "ativa": ativa == "lares"},
        {"url": reverse("acolhimentos_lista"), "rotulo": "Acolhimentos", "icone": "paw-print", "ativa": ativa == "acolhimentos"},
    ]


# --------------------------------------------------------------------------- Lares

def _filtrar_lares(request, qs):
    q = request.GET.get("q", "")
    situacao = valido(request.GET.get("situacao", ""), SITUACOES_LAR)
    qs = busca(qs, q, "responsavel", "cidade", "bairro", "email")
    if situacao == "inativo":
        qs = qs.filter(status="inativo")
    elif situacao == "ocupado":
        qs = qs.filter(status="disponivel", ocupados__gte=F("capacidade"))
    elif situacao == "disponivel":
        qs = qs.filter(status="disponivel", ocupados__lt=F("capacidade"))
    return qs, {"q": q, "situacao": situacao}


def _estatisticas(user):
    lares = lares_com_ocupacao(user).filter(status="disponivel")
    capacidade = lares.aggregate(t=Sum("capacidade"))["t"] or 0
    ocupados = acolhimentos_permitidos(user).filter(status="ativo").count()
    disponiveis = lares.filter(ocupados__lt=F("capacidade")).count()
    return lares_com_ocupacao(user).count(), disponiveis, ocupados, max(capacidade - ocupados, 0)


def _contexto_lares(request, total, qs):
    n_lares, disponiveis, ocupados, vagas = _estatisticas(request.user)
    return {
        "classe_pagina": "foster-container",
        "classe_painel": "foster-panel",
        "classe_tabela": "foster-table",
        "prefixo_aba": "foster",
        "abas": _abas("lares"),
        "cab": {
            "eyebrow": "ACOLHIMENTO",
            "titulo": "Lar Temporário",
            "subtitulo": "Gerencie os lares temporários e acompanhe os animais acolhidos.",
            "acao": "Cadastrar lar",
        },
        "stats": [
            {"icone": "house", "cor": "blue", "rotulo": "Total de lares", "valor": n_lares},
            {"icone": "house-plus", "cor": "green", "rotulo": "Lares com vaga", "valor": disponiveis},
            {"icone": "paw-print", "cor": "orange", "rotulo": "Animais acolhidos", "valor": ocupados},
            {"icone": "calendar-clock", "cor": "purple", "rotulo": "Vagas livres", "valor": vagas},
        ],
        "painel": {"titulo": "Lares temporários cadastrados", "subtitulo": "Consulte e gerencie os responsáveis pelo acolhimento.", "contagem": "lar,lares"},
        "filtros_def": [
            {"nome": "q", "tipo": "busca", "rotulo": "Buscar por responsável ou cidade..."},
            {"nome": "situacao", "tipo": "select", "rotulo": "Todas as situações", "opcoes": SITUACOES_LAR},
        ],
        "vazio": {"icone": "house", "titulo": "Nenhum lar encontrado", "texto": "Cadastre o primeiro lar temporário."},
    }


recurso_lares = Recurso(
    prefixo="lares",
    modelo=LarTemporario,
    formulario=LarTemporarioForm,
    queryset=lares_com_ocupacao,
    template_lista="lar_temporario/lares_lista.html",
    singular="lar temporário",
    eyebrow="LAR TEMPORÁRIO",
    titulo_novo="Cadastrar lar temporário",
    titulo_editar="Editar lar temporário",
    subtitulo_form="Informe os dados da pessoa responsável pelo acolhimento.",
    filtrar=_filtrar_lares,
    contexto=_contexto_lares,
    bloqueio_exclusao=motivo_bloqueio_exclusao_lar,
    nome_objeto=lambda lar: f"Lar de {lar.responsavel}",
    com_cep=True,
)


# --------------------------------------------------------------------- Acolhimentos

def _filtrar_acolhimentos(request, qs):
    q = request.GET.get("q", "")
    status = valido(request.GET.get("status", ""), Acolhimento.STATUS)
    qs = busca(qs, q, "animal__nome", "lar__responsavel")
    if status:
        qs = qs.filter(status=status)
    return qs, {"q": q, "status": status}


def _contexto_acolhimentos(request, total, qs):
    hoje = timezone.localdate()
    return {
        "classe_pagina": "foster-container",
        "classe_painel": "foster-panel",
        "classe_tabela": "foster-table",
        "prefixo_aba": "foster",
        "abas": _abas("acolhimentos"),
        "hoje": hoje,
        "cab": {
            "eyebrow": "ACOLHIMENTO",
            "titulo": "Lar Temporário",
            "subtitulo": "Gerencie os lares temporários e acompanhe os animais acolhidos.",
            "acao": "Registrar acolhimento",
        },
        "stats": [
            {"icone": "list", "cor": "blue", "rotulo": "Total de acolhimentos", "valor": total.count()},
            {"icone": "paw-print", "cor": "green", "rotulo": "Ativos", "valor": total.filter(status="ativo").count()},
            {"icone": "circle-check", "cor": "purple", "rotulo": "Finalizados", "valor": total.filter(status="finalizado").count()},
            {
                "icone": "calendar-clock",
                "cor": "orange",
                "rotulo": "Previsão de saída vencida",
                "valor": total.filter(status="ativo", previsao_saida__lt=hoje).count(),
            },
        ],
        "painel": {"titulo": "Acolhimentos", "subtitulo": "Acompanhe os animais que estão em lares temporários.", "contagem": "acolhimento,acolhimentos"},
        "filtros_def": [
            {"nome": "q", "tipo": "busca", "rotulo": "Buscar por animal ou responsável..."},
            {"nome": "status", "tipo": "select", "rotulo": "Todas as situações", "opcoes": Acolhimento.STATUS},
        ],
        "vazio": {"icone": "paw-print", "titulo": "Nenhum acolhimento encontrado", "texto": "Registre o primeiro acolhimento."},
    }


recurso_acolhimentos = Recurso(
    prefixo="acolhimentos",
    modelo=Acolhimento,
    formulario=AcolhimentoForm,
    queryset=acolhimentos_permitidos,
    template_lista="lar_temporario/acolhimentos_lista.html",
    singular="acolhimento",
    eyebrow="LAR TEMPORÁRIO",
    titulo_novo="Registrar acolhimento",
    titulo_editar="Editar acolhimento",
    subtitulo_form="Associe um animal a um lar temporário.",
    filtrar=_filtrar_acolhimentos,
    contexto=_contexto_acolhimentos,
    inicial=lambda request: {"data_entrada": data_hoje()},
    nome_objeto=lambda a: f"{a.animal.nome} em {a.lar}",
)
