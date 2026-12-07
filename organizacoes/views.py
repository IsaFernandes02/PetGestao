from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.conf import settings
from django.db.models import Count

from core.crud import Recurso, urls_do_recurso
from core.listagem import busca

from .forms import OrganizacaoForm
from .models import Organizacao
from .servicos import CepError, consultar_cep


def _filtrar(request, qs):
    q = request.GET.get("q", "")
    return busca(qs, q, "nome", "cnpj", "cidade"), {"q": q}


def _contexto(request, total, qs):
    return {
        "cab": {
            "eyebrow": "PLATAFORMA",
            "titulo": "Organizações",
            "subtitulo": "Administre as ONGs cadastradas na plataforma.",
            "acao": "Nova organização",
        },
        "stats": [
            {"icone": "building-2", "cor": "blue", "rotulo": "Organizações", "valor": total.count()},
            {"icone": "paw-print", "cor": "green", "rotulo": "Animais cadastrados", "valor": _total_animais()},
        ],
        "painel": {"titulo": "Lista de organizações", "subtitulo": "Consulte e gerencie as ONGs.", "contagem": "organização,organizações"},
        "filtros_def": [{"nome": "q", "tipo": "busca", "rotulo": "Buscar por nome, CNPJ ou cidade..."}],
        "vazio": {"icone": "building-2", "titulo": "Nenhuma organização encontrada", "texto": "Cadastre a primeira organização."},
    }


def _total_animais():
    from animais.models import Animal

    return Animal.objects.count()


def _bloqueio(org):
    if org.animais.exists() or org.membros.exists():
        return "Esta organização possui usuários ou animais cadastrados e não pode ser excluída."
    return None


recurso = Recurso(
    prefixo="organizacoes",
    modelo=Organizacao,
    formulario=OrganizacaoForm,
    queryset=lambda user: Organizacao.objects.all(),
    template_lista="organizacoes/lista.html",
    singular="organização",
    eyebrow="PLATAFORMA",
    titulo_novo="Nova organização",
    titulo_editar="Editar organização",
    subtitulo_form="Dados cadastrais e endereço da ONG.",
    filtrar=_filtrar,
    contexto=_contexto,
    bloqueio_exclusao=_bloqueio,
    restrito_admin=True,
    com_cep=True,
)


@require_GET
def cep_json(request):
    """
    Consulta pública de CEP (a tela de cadastro é anônima), com limite por IP.
    Devolve {cep, rua, bairro, cidade, estado} ou {erro}.
    """
    ip = request.META.get("REMOTE_ADDR", "?")
    chave = f"cep:{ip}"
    cache.add(chave, 0, timeout=60)
    try:
        usos = cache.incr(chave)
    except ValueError:
        usos = 1
    if usos > settings.CEP_LIMITE_POR_MINUTO:
        return JsonResponse({"erro": "Muitas consultas. Aguarde um minuto."}, status=429)

    try:
        return JsonResponse(consultar_cep(request.GET.get("cep", "")))
    except CepError as erro:
        return JsonResponse({"erro": str(erro)}, status=400)
