"""
Escopo por organização (multi-ONG).

Regra de ouro: cada ONG só enxerga os próprios dados. O administrador da plataforma enxerga tudo.
Toda consulta de dados do sistema passa por `da_organizacao()`; é isso que impede uma ONG de
ver ou editar registros de outra (inclusive pela URL).
"""

from functools import wraps

from django.core.exceptions import PermissionDenied


def perfil_de(user):
    if not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "perfil", None)


def eh_admin(user):
    """Administrador da plataforma: perfil 'admin' ou superusuário do Django."""
    if not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser:
        return True
    perfil = perfil_de(user)
    return perfil is not None and perfil.tipo == "admin"


def organizacao_de(user):
    perfil = perfil_de(user)
    return perfil.organizacao if perfil is not None else None


def eh_responsavel(user):
    perfil = perfil_de(user)
    return perfil is not None and perfil.tipo == "ong" and perfil.responsavel


def da_organizacao(queryset, user, campo="organizacao"):
    """Filtra o queryset pela organização do usuário. `campo` pode atravessar relações ("animal__organizacao")."""
    if eh_admin(user):
        return queryset
    perfil = perfil_de(user)
    if perfil is None or perfil.organizacao_id is None:
        return queryset.none()
    return queryset.filter(**{campo: perfil.organizacao_id})


def somente_admin(view):
    @wraps(view)
    def interna(request, *args, **kwargs):
        if not eh_admin(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return interna


# --- Atalhos usados por várias telas e pela API -------------------------------------------------

def animais_permitidos(user):
    from animais.models import Animal

    return da_organizacao(Animal.objects.all(), user)


def registros_permitidos(user):
    from petcare.models import RegistroSaude

    return da_organizacao(RegistroSaude.objects.select_related("animal"), user, "animal__organizacao")


def lares_permitidos(user):
    from django.db.models import Count, Q

    from lar_temporario.models import LarTemporario

    # `ocupados` já vem calculado (uma consulta só) para a listagem e para o cálculo de vagas.
    qs = LarTemporario.objects.annotate(ocupados=Count("acolhimentos", filter=Q(acolhimentos__status="ativo")))
    return da_organizacao(qs, user)


def acolhimentos_permitidos(user):
    from lar_temporario.models import Acolhimento

    return da_organizacao(Acolhimento.objects.select_related("animal", "lar"), user, "animal__organizacao")


def voluntarios_permitidos(user):
    from voluntpet.models import Voluntario

    return da_organizacao(Voluntario.objects.all(), user)


def produtos_permitidos(user):
    from ajudapet.models import Produto

    return da_organizacao(Produto.objects.all(), user)


def doadores_permitidos(user):
    from ajudapet.models import Doador

    return da_organizacao(Doador.objects.all(), user)


def movimentacoes_permitidas(user):
    from ajudapet.models import Movimentacao

    return da_organizacao(Movimentacao.objects.select_related("produto", "doador"), user, "produto__organizacao")
