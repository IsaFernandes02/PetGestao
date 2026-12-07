"""Cálculo dos números e gráficos do dashboard (tudo filtrado pela ONG do usuário)."""

from datetime import date, timedelta

from django.db.models import Count
from django.utils import timezone

from core.escopo import (
    acolhimentos_permitidos,
    animais_permitidos,
    eh_admin,
    movimentacoes_permitidas,
    organizacao_de,
    produtos_permitidos,
    registros_permitidos,
    voluntarios_permitidos,
)

PERIODOS = [
    ("week", "Esta semana"),
    ("month", "Este mês"),
    ("year", "Este ano"),
    ("all", "Todo o período"),
]
DIAS_SEMANA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def inicio_do_periodo(periodo, hoje):
    if periodo == "week":
        return hoje - timedelta(days=6)
    if periodo == "month":
        return hoje.replace(day=1)
    if periodo == "year":
        return hoje.replace(month=1, day=1)
    return None


def agrupar(datas, periodo, hoje, ano_inicial):
    """Conta `datas` em baldes do período. Devolve (rótulos, contagens)."""
    if periodo == "week":
        dias = [hoje - timedelta(days=i) for i in range(6, -1, -1)]
        rotulos = [DIAS_SEMANA[d.weekday()] for d in dias]
        contagem = [sum(1 for x in datas if x == d) for d in dias]
    elif periodo == "month":
        rotulos = ["Semana 1", "Semana 2", "Semana 3", "Semana 4"]
        contagem = [0, 0, 0, 0]
        for x in datas:
            contagem[min((x.day - 1) // 7, 3)] += 1
    elif periodo == "year":
        rotulos = MESES
        contagem = [sum(1 for x in datas if x.month == m) for m in range(1, 13)]
    else:
        anos = list(range(ano_inicial, hoje.year + 1))
        rotulos = [str(a) for a in anos]
        contagem = [sum(1 for x in datas if x.year == a) for a in anos]
    return rotulos, contagem


def _datas(qs, campo, inicio):
    """Lista de datas (date) de um campo, já limitadas ao início do período."""
    valores = qs.exclude(**{f"{campo}__isnull": True}).values_list(campo, flat=True)
    datas = [timezone.localtime(v).date() if hasattr(v, "hour") else v for v in valores]
    return [d for d in datas if inicio is None or d >= inicio]


def montar_dashboard(user, periodo):
    hoje = timezone.localdate()
    if periodo not in dict(PERIODOS):
        periodo = "month"
    inicio = inicio_do_periodo(periodo, hoje)

    animais = animais_permitidos(user)
    registros = registros_permitidos(user)
    acolhimentos = acolhimentos_permitidos(user)
    movimentos = movimentacoes_permitidas(user)
    produtos = list(produtos_permitidos(user).com_saldo())

    resumo = {
        "animais": animais.count(),
        "adocoes": animais.filter(situacao="adotado").count(),
        "cuidados_pendentes": registros.filter(status="pendente").count(),
        "lares_ativos": acolhimentos.filter(status="ativo").count(),
        "voluntarios": voluntarios_permitidos(user).filter(status="ativo").count(),
        "doacoes": movimentos.filter(tipo="entrada").count(),
    }

    # ---- gráficos
    ano_inicial = min(
        [d.year for d in _datas(animais, "criado_em", None)] + [d.year for d in _datas(movimentos, "data", None)] + [hoje.year]
    )
    rot, entradas = agrupar(_datas(animais, "criado_em", inicio), periodo, hoje, ano_inicial)
    _, adocoes = agrupar(_datas(animais.filter(situacao="adotado"), "adotado_em", inicio), periodo, hoje, ano_inicial)
    rot_d, doacoes = agrupar(_datas(movimentos.filter(tipo="entrada"), "data", inicio), periodo, hoje, ano_inicial)

    situacoes = animais.values("situacao").annotate(n=Count("id"))
    por_situacao = {s["situacao"]: s["n"] for s in situacoes}
    from animais.models import Animal
    from ajudapet.models import Produto

    por_categoria = {}
    for p in produtos:
        por_categoria[p.categoria] = por_categoria.get(p.categoria, 0) + max(p.saldo_calc or 0, 0)

    graficos = {
        "situacao": {
            "labels": [nome for _, nome in Animal.SITUACOES],
            "values": [por_situacao.get(cod, 0) for cod, _ in Animal.SITUACOES],
        },
        "movimento": {"labels": rot, "entradas": entradas, "adocoes": adocoes},
        "doacoes": {"labels": rot_d, "values": doacoes},
        "estoque": {
            "labels": [nome for cod, nome in Produto.CATEGORIAS if cod in por_categoria],
            "values": [por_categoria[cod] for cod, _ in Produto.CATEGORIAS if cod in por_categoria],
        },
    }

    # ---- alertas
    alertas = []
    atrasados = registros.filter(status="pendente", data_retorno__lt=hoje).count()
    if atrasados:
        alertas.append({"titulo": "Cuidados atrasados", "texto": f"{atrasados} cuidado(s) pendente(s) com a data já vencida.", "tipo": "warning"})
    baixos = [p for p in produtos if p.estoque_baixo]
    if baixos:
        nomes = ", ".join(p.nome for p in baixos[:3]) + ("…" if len(baixos) > 3 else "")
        alertas.append({"titulo": "Estoque baixo", "texto": f"{len(baixos)} produto(s) no estoque mínimo: {nomes}.", "tipo": "danger"})
    saidas_vencidas = acolhimentos.filter(status="ativo", previsao_saida__lt=hoje).count()
    if saidas_vencidas:
        alertas.append({"titulo": "Acolhimentos vencidos", "texto": f"{saidas_vencidas} acolhimento(s) passaram da previsão de saída.", "tipo": "warning"})
    if not alertas:
        alertas.append({"titulo": "Tudo em dia", "texto": "Nenhuma pendência no momento.", "tipo": "success"})

    # ---- próximos compromissos
    compromissos = [
        {
            "titulo": f"{r.get_tipo_display()} — {r.animal.nome}",
            "texto": f"{r.data_retorno:%d/%m/%Y} • {r.descricao}",
            "tipo": "calendar",
        }
        for r in registros.filter(status="pendente", data_retorno__gte=hoje, data_retorno__lte=hoje + timedelta(days=30)).order_by("data_retorno")[:5]
    ]

    # ---- atividades recentes (as últimas de cada módulo, mescladas)
    eventos = []
    for a in animais.order_by("-criado_em")[:5]:
        eventos.append((a.criado_em, "paw", "Animal cadastrado", a.nome))
    for m in movimentos.filter(tipo="entrada").order_by("-criado_em")[:5]:
        eventos.append((m.criado_em, "gift", "Doação registrada", f"{m.quantidade} × {m.produto.nome}"))
    for v in voluntarios_permitidos(user).order_by("-criado_em")[:5]:
        eventos.append((v.criado_em, "user", "Voluntário cadastrado", v.nome))
    for c in registros.order_by("-criado_em")[:5]:
        eventos.append((c.criado_em, "stethoscope", "Cuidado registrado", f"{c.get_tipo_display()} — {c.animal.nome}"))
    for ac in acolhimentos.order_by("-criado_em")[:5]:
        eventos.append((ac.criado_em, "house", "Acolhimento registrado", f"{ac.animal.nome} em {ac.lar}"))
    eventos.sort(key=lambda e: e[0], reverse=True)
    atividades = [{"quando": q, "tipo": t, "titulo": ti, "texto": tx} for q, t, ti, tx in eventos[:6]]

    org = organizacao_de(user)
    return {
        "resumo": resumo,
        "graficos": graficos,
        "alertas": alertas,
        "compromissos": compromissos,
        "atividades": atividades,
        "periodo": periodo,
        "periodos": PERIODOS,
        "nome_org": org.nome if org else ("Todas as organizações" if eh_admin(user) else "Sem organização"),
        "hoje": hoje,
        "primeiro_nome": (user.first_name or user.username).split()[0],
    }
