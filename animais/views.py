from core.crud import Recurso
from core.escopo import animais_permitidos  # noqa: F401  (reexportado: usado por outros módulos)
from core.listagem import busca, valido
from lar_temporario.regras import motivo_bloqueio_exclusao_animal

from .forms import AnimalForm
from .models import Animal


def _filtrar(request, qs):
    q = request.GET.get("q", "")
    especie = valido(request.GET.get("especie", ""), Animal.ESPECIES)
    situacao = valido(request.GET.get("situacao", ""), Animal.SITUACOES)
    qs = busca(qs.select_related("organizacao"), q, "nome", "raca")
    if especie:
        qs = qs.filter(especie=especie)
    if situacao:
        qs = qs.filter(situacao=situacao)
    return qs, {"q": q, "especie": especie, "situacao": situacao}


def _contar(total, situacao):
    return total.filter(situacao=situacao).count()


def _contexto(request, total, qs):
    return {
        "classe_pagina": "animais-pagina",
        "cab": {
            "eyebrow": "GERENCIAMENTO",
            "titulo": "Animais",
            "subtitulo": "Gerencie os animais cadastrados na sua organização.",
            "acao": "Cadastrar animal",
        },
        "stats": [
            {"icone": "paw-print", "cor": "blue", "rotulo": "Total de animais", "valor": total.count()},
            {"icone": "heart", "cor": "green", "rotulo": "Disponíveis para adoção", "valor": _contar(total, "abrigado")},
            {"icone": "activity", "cor": "orange", "rotulo": "Em tratamento", "valor": _contar(total, "em_tratamento")},
            {"icone": "house", "cor": "purple", "rotulo": "Em lar temporário", "valor": _contar(total, "lar_temporario")},
        ],
        "painel": {"titulo": "Lista de animais", "subtitulo": "Acompanhe e gerencie os cadastros.", "contagem": "animal,animais"},
        "filtros_def": [
            {"nome": "q", "tipo": "busca", "rotulo": "Buscar por nome ou raça..."},
            {"nome": "especie", "tipo": "select", "rotulo": "Todas as espécies", "opcoes": Animal.ESPECIES},
            {"nome": "situacao", "tipo": "select", "rotulo": "Todas as situações", "opcoes": Animal.SITUACOES},
        ],
        "vazio": {"icone": "paw-print", "titulo": "Nenhum animal encontrado", "texto": "Cadastre o primeiro animal da organização."},
    }


recurso = Recurso(
    prefixo="animais",
    modelo=Animal,
    formulario=AnimalForm,
    queryset=animais_permitidos,
    template_lista="animais/lista.html",
    singular="animal",
    eyebrow="GERENCIAMENTO",
    titulo_novo="Cadastrar animal",
    titulo_editar="Editar animal",
    subtitulo_form="Informe os dados do animal.",
    filtrar=_filtrar,
    contexto=_contexto,
    bloqueio_exclusao=motivo_bloqueio_exclusao_animal,
)
