import csv
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Min, Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from animais.models import Animal
from core.escopo import animais_permitidos, eh_admin as usuario_eh_admin, organizacao_de
from organizacoes.models import Organizacao
from petcare.models import RegistroSaude


def protege_csv(valor):
    """Evita "injeção de fórmula" ao abrir o CSV no Excel/Sheets: texto que começa com = + - @ vira texto puro."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@", "\t", "\r") else texto


def montar_relatorio(request):
    user = request.user
    eh_admin = usuario_eh_admin(user)
    hoje = timezone.localdate()
    limite = hoje + timedelta(days=7)

    org = request.GET.get("organizacao", "")
    especie = request.GET.get("especie", "")
    situacao = request.GET.get("situacao", "")
    tipo = request.GET.get("tipo", "")
    inicio = request.GET.get("inicio", "")
    fim = request.GET.get("fim", "")

    animais_base = animais_permitidos(user)
    if eh_admin and org.isdigit():
        animais_base = animais_base.filter(organizacao_id=int(org))
    if especie in dict(Animal.ESPECIES):
        animais_base = animais_base.filter(especie=especie)
    if situacao in dict(Animal.SITUACOES):
        animais_base = animais_base.filter(situacao=situacao)

    animais = (
        animais_base.select_related("organizacao")
        .annotate(
            total_vacinas=Count("registros_saude", filter=Q(registros_saude__tipo="vacina")),
            proximo_retorno=Min(
                "registros_saude__data_retorno",
                filter=Q(registros_saude__data_retorno__gte=hoje),
            ),
        )
        .order_by("nome")
    )
    lista_animais = list(animais)

    registros = RegistroSaude.objects.filter(animal__in=animais_base).select_related(
        "animal", "animal__organizacao"
    )
    if tipo in dict(RegistroSaude.TIPOS):
        registros = registros.filter(tipo=tipo)
    try:
        if inicio:
            registros = registros.filter(data__gte=date.fromisoformat(inicio))
        if fim:
            registros = registros.filter(data__lte=date.fromisoformat(fim))
    except ValueError:
        pass
    registros = registros.order_by("-data", "-id")

    if eh_admin:
        nome_ong = "Todas as organizações"
        if org.isdigit():
            escolhida = Organizacao.objects.filter(pk=int(org)).first()
            if escolhida:
                nome_ong = escolhida.nome
    elif organizacao_de(user) is not None:
        nome_ong = organizacao_de(user).nome
    else:
        nome_ong = "Sem organização"

    resumo = {
        "total_animais": len(lista_animais),
        "por_especie": [
            (nome, animais_base.filter(especie=valor).count())
            for valor, nome in Animal.ESPECIES
        ],
        "por_situacao": [
            (nome, animais_base.filter(situacao=valor).count())
            for valor, nome in Animal.SITUACOES
        ],
        "total_registros": registros.count(),
        "vencidos": registros.filter(status="pendente", data_retorno__lt=hoje).count(),
        "proximos": registros.filter(status="pendente", data_retorno__gte=hoje, data_retorno__lte=limite).count(),
    }

    return {
        "cab_titulo": "Relatórios",
        "nome_ong": nome_ong,
        "eh_admin": eh_admin,
        "animais": lista_animais,
        "registros": registros,
        "resumo": resumo,
        "organizacoes": Organizacao.objects.all().order_by("nome") if eh_admin else [],
        "tipos": RegistroSaude.TIPOS,
        "especies": Animal.ESPECIES,
        "situacoes": Animal.SITUACOES,
        "filtros": {
            "organizacao": org, "especie": especie, "situacao": situacao,
            "tipo": tipo, "inicio": inicio, "fim": fim,
        },
        "hoje": hoje,
        "limite": limite,
        "query": request.GET.urlencode(),
    }


@login_required
def saude(request):
    return render(request, "relatorios/saude.html", montar_relatorio(request))


@login_required
def saude_csv(request):
    dados = montar_relatorio(request)
    tabela = request.GET.get("tabela", "saude")

    resposta = HttpResponse(content_type="text/csv; charset=utf-8")
    resposta["Content-Disposition"] = f'attachment; filename="relatorio_{tabela}.csv"'
    resposta.write("\ufeff")
    escritor = csv.writer(resposta, delimiter=";")

    if tabela == "animais":
        escritor.writerow(["Nome", "Espécie", "Raça", "Idade", "Situação", "ONG", "Vacinas", "Próximo retorno"])
        for a in dados["animais"]:
            escritor.writerow([protege_csv(c) for c in [
                a.nome,
                a.get_especie_display(),
                a.raca,
                a.idade_texto,
                a.get_situacao_display(),
                a.organizacao.nome,
                a.total_vacinas,
                a.proximo_retorno.strftime("%d/%m/%Y") if a.proximo_retorno else "",
            ]])
    else:
        escritor.writerow(["Animal", "ONG", "Tipo", "Descrição", "Data", "Retorno", "Situação"])
        for r in dados["registros"]:
            escritor.writerow([protege_csv(c) for c in [
                r.animal.nome,
                r.animal.organizacao.nome,
                r.get_tipo_display(),
                r.descricao,
                r.data.strftime("%d/%m/%Y"),
                r.data_retorno.strftime("%d/%m/%Y") if r.data_retorno else "",
                r.get_status_display(),
            ]])
    return resposta