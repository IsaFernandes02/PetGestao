from core.crud import Recurso
from core.escopo import da_organizacao, voluntarios_permitidos  # noqa: F401
from core.listagem import busca, valido

from .forms import VoluntarioForm
from .models import Voluntario


def _filtrar(request, qs):
    q = request.GET.get("q", "")
    area = valido(request.GET.get("area", ""), Voluntario.AREAS)
    status = valido(request.GET.get("status", ""), Voluntario.STATUS)
    qs = busca(qs, q, "nome", "email", "habilidades")
    if area:
        qs = qs.filter(area=area)
    if status:
        qs = qs.filter(status=status)
    return qs, {"q": q, "area": area, "status": status}


def _contexto(request, total, qs):
    return {
        "classe_pagina": "volunteer-container",
        "cab": {
            "eyebrow": "GESTÃO DE PESSOAS",
            "titulo": "VoluntPet",
            "subtitulo": "Organize os voluntários e acompanhe a disponibilidade de quem ajuda a ONG.",
            "acao": "Cadastrar voluntário",
        },
        "stats": [
            {"icone": "users", "cor": "blue", "rotulo": "Total de voluntários", "valor": total.count()},
            {"icone": "user-check", "cor": "green", "rotulo": "Voluntários ativos", "valor": total.filter(status="ativo").count()},
            {"icone": "user-x", "cor": "orange", "rotulo": "Voluntários inativos", "valor": total.filter(status="inativo").count()},
            {"icone": "briefcase-business", "cor": "purple", "rotulo": "Áreas de atuação", "valor": total.values("area").distinct().count()},
        ],
        "painel": {"titulo": "Lista de voluntários", "subtitulo": "Consulte e gerencie as pessoas voluntárias.", "contagem": "voluntário,voluntários"},
        "filtros_def": [
            {"nome": "q", "tipo": "busca", "rotulo": "Buscar por nome, e-mail ou habilidade..."},
            {"nome": "area", "tipo": "select", "rotulo": "Todas as áreas", "opcoes": Voluntario.AREAS},
            {"nome": "status", "tipo": "select", "rotulo": "Todas as situações", "opcoes": Voluntario.STATUS},
        ],
        "vazio": {"icone": "users", "titulo": "Nenhum voluntário encontrado", "texto": "Cadastre o primeiro voluntário da organização."},
    }


recurso = Recurso(
    prefixo="voluntpet",
    modelo=Voluntario,
    formulario=VoluntarioForm,
    queryset=voluntarios_permitidos,
    template_lista="voluntpet/lista.html",
    singular="voluntário",
    eyebrow="VOLUNTPET",
    titulo_novo="Cadastrar voluntário",
    titulo_editar="Editar voluntário",
    subtitulo_form="Preencha os dados da pessoa voluntária.",
    filtrar=_filtrar,
    contexto=_contexto,
)
