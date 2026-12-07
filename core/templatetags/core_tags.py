from django import template

register = template.Library()


@register.filter
def pegar(dicionario, chave):
    """{{ meu_dict|pegar:chave }} — acessa um dicionário por chave dinâmica."""
    try:
        return dicionario.get(chave, "")
    except AttributeError:
        return ""


@register.filter
def plural(numero, formas):
    """{{ n|plural:"animal,animais" }} -> "1 animal" / "3 animais"."""
    singular, _, plural_ = formas.partition(",")
    return f"{numero} {singular if numero == 1 else plural_}"


@register.simple_tag
def classe_status(mapa, valor):
    return mapa.get(valor, "")


@register.filter
def telefone_link(valor):
    """Só dígitos e +, para usar em href="tel:"."""
    return "".join(c for c in (valor or "") if c.isdigit() or c == "+")


@register.simple_tag
def recurso_url(recurso, acao, *args):
    """{% recurso_url recurso "editar" objeto.pk %} -> /animais/3/editar/"""
    from django.urls import reverse

    return reverse(f"{recurso.prefixo}_{acao}", args=args or None)
