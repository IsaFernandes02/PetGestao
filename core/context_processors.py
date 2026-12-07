from django.urls import NoReverseMatch, reverse

from .escopo import eh_admin, perfil_de

MENU = [
    ("dashboard", "Dashboard", "layout-dashboard", "/dashboard/"),
    ("animais_lista", "Animais", "paw-print", "/animais/"),
    ("petcare_lista", "PetCare", "heart-pulse", "/petcare/"),
    ("ajudapet_produtos_lista", "AjudaPet", "hand-heart", "/ajudapet/"),
    ("voluntpet_lista", "VoluntPet", "users", "/voluntpet/"),
    ("lares_lista", "Lar Temporário", "house", "/lar-temporario/"),
    ("relatorio_saude", "Relatórios", "file-text", "/relatorios/"),
]


def _iniciais(nome):
    partes = [p for p in (nome or "").split() if p]
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[-1][0]).upper()


def menu(request):
    """Disponibiliza o menu lateral e os dados do usuário em todos os templates."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}

    itens = []
    for nome_url, rotulo, icone, prefixo in MENU:
        try:
            url = reverse(nome_url)
        except NoReverseMatch:
            continue
        itens.append({"url": url, "rotulo": rotulo, "icone": icone, "ativo": request.path.startswith(prefixo)})
    if eh_admin(user):
        itens.append(
            {
                "url": reverse("organizacoes_lista"),
                "rotulo": "Organizações",
                "icone": "building-2",
                "ativo": request.path.startswith("/organizacoes/"),
            }
        )

    perfil = perfil_de(user)
    nome = user.get_full_name() or user.username
    if eh_admin(user):
        papel = "Administrador da plataforma"
    elif perfil is not None and perfil.responsavel:
        papel = "Administrador da ONG"
    else:
        papel = "Colaborador"
    return {
        "menu_itens": itens,
        "usuario_nome": nome,
        "usuario_iniciais": _iniciais(nome),
        "usuario_papel": papel,
        "usuario_org": perfil.organizacao.nome if perfil is not None and perfil.organizacao_id else "",
    }
