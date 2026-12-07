from datetime import timedelta

from django.utils import timezone

from core.crud import Recurso
from core.escopo import registros_permitidos
from core.listagem import busca, valido

from .forms import RegistroSaudeForm
from .models import RegistroSaude


def _filtrar(request, qs):
    q = request.GET.get("q", "")
    tipo = valido(request.GET.get("tipo", ""), RegistroSaude.TIPOS)
    status = valido(request.GET.get("status", ""), RegistroSaude.STATUS)
    qs = busca(qs, q, "animal__nome", "descricao", "responsavel")
    if tipo:
        qs = qs.filter(tipo=tipo)
    if status:
        qs = qs.filter(status=status)
    return qs, {"q": q, "tipo": tipo, "status": status}


def _contexto(request, total, qs):
    hoje = timezone.localdate()
    pendentes = total.filter(status="pendente")
    proximos = pendentes.filter(data_retorno__gte=hoje).order_by("data_retorno")[:4]
    return {
        "classe_pagina": "petcare-container",
        "hoje": hoje,
        "proximos": proximos,
        "cab": {
            "eyebrow": "SAÚDE E BEM-ESTAR",
            "titulo": "PetCare",
            "subtitulo": "Acompanhe consultas, vacinas, medicamentos e retornos dos animais.",
            "acao": "Registrar cuidado",
        },
        "stats": [
            {"icone": "clipboard-list", "cor": "blue", "rotulo": "Total de registros", "valor": total.count()},
            {"icone": "clock", "cor": "orange", "rotulo": "Pendentes", "valor": pendentes.count()},
            {"icone": "syringe", "cor": "green", "rotulo": "Vacinas registradas", "valor": total.filter(tipo="vacina").count()},
            {
                "icone": "calendar-clock",
                "cor": "purple",
                "rotulo": "Retornos nos próximos 7 dias",
                "valor": pendentes.filter(data_retorno__gte=hoje, data_retorno__lte=hoje + timedelta(days=7)).count(),
            },
        ],
        "painel": {"titulo": "Histórico de cuidados", "subtitulo": "Consulte e gerencie os registros de saúde dos animais.", "contagem": "registro,registros"},
        "filtros_def": [
            {"nome": "q", "tipo": "busca", "rotulo": "Buscar por animal ou descrição..."},
            {"nome": "tipo", "tipo": "select", "rotulo": "Todos os tipos", "opcoes": RegistroSaude.TIPOS},
            {"nome": "status", "tipo": "select", "rotulo": "Todas as situações", "opcoes": RegistroSaude.STATUS},
        ],
        "vazio": {"icone": "clipboard-x", "titulo": "Nenhum registro encontrado", "texto": "Registre o primeiro cuidado de um animal."},
    }


recurso = Recurso(
    prefixo="petcare",
    modelo=RegistroSaude,
    formulario=RegistroSaudeForm,
    queryset=registros_permitidos,
    template_lista="petcare/lista.html",
    singular="registro de saúde",
    eyebrow="ACOMPANHAMENTO",
    titulo_novo="Registrar cuidado",
    titulo_editar="Editar cuidado",
    subtitulo_form="Informe os dados do atendimento ou procedimento.",
    filtrar=_filtrar,
    contexto=_contexto,
    nome_objeto=lambda r: f"{r.get_tipo_display()} de {r.animal.nome}",
)

