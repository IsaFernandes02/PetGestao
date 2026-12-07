"""Pequenos utilitários para filtros de listagem (busca por texto e filtros por GET)."""

from django.db.models import Q


def busca(qs, texto, *campos):
    """Filtra `qs` onde qualquer um dos `campos` contém `texto` (sem diferenciar maiúsculas)."""
    texto = (texto or "").strip()
    if not texto:
        return qs
    condicao = Q()
    for campo in campos:
        condicao |= Q(**{f"{campo}__icontains": texto})
    return qs.filter(condicao)


def valido(valor, opcoes):
    """Devolve `valor` apenas se for uma das opções (aceita lista de pares do `choices`)."""
    codigos = {c for c, _ in opcoes}
    return valor if valor in codigos else ""
