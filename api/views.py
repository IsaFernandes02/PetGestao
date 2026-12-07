from django.conf import settings
from django.core.cache import cache
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from core.escopo import (
    acolhimentos_permitidos,
    animais_permitidos,
    eh_admin,
    lares_permitidos,
    perfil_de,
    registros_permitidos,
    voluntarios_permitidos,
)
from lar_temporario.regras import motivo_bloqueio_exclusao_animal, motivo_bloqueio_exclusao_lar
from organizacoes.models import Organizacao
from organizacoes.servicos import CepError, consultar_cep

from .serializers import (
    AcolhimentoSerializer,
    AnimalSerializer,
    LarTemporarioSerializer,
    OrganizacaoSerializer,
    RegistroSaudeSerializer,
    VoluntarioSerializer,
)


class SomenteAdminEscreve(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return eh_admin(request.user)


class OrganizacaoViewSet(viewsets.ModelViewSet):
    serializer_class = OrganizacaoSerializer
    permission_classes = [SomenteAdminEscreve]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        qs = Organizacao.objects.all().order_by("nome")
        if eh_admin(self.request.user):
            return qs
        perfil = perfil_de(self.request.user)
        if perfil is None:
            return qs.none()
        return qs.filter(pk=perfil.organizacao_id)


class PorOrganizacaoViewSet(viewsets.ModelViewSet):
    """Base dos recursos que têm o campo `organizacao`: ONG grava na própria; admin precisa informar."""

    def perform_create(self, serializer):
        if eh_admin(self.request.user):
            if not serializer.validated_data.get("organizacao"):
                raise ValidationError({"organizacao": "Obrigatório para administrador."})
            serializer.save()
            return
        perfil = perfil_de(self.request.user)
        if perfil is None or perfil.organizacao is None:
            raise PermissionDenied("Usuário sem organização.")
        serializer.save(organizacao=perfil.organizacao)

    def perform_update(self, serializer):
        if eh_admin(self.request.user):
            serializer.save()
        else:
            serializer.save(organizacao=perfil_de(self.request.user).organizacao)

    def checar_exclusao(self, instance):
        return None

    def perform_destroy(self, instance):
        motivo = self.checar_exclusao(instance)
        if motivo:
            raise ValidationError({"detail": motivo})
        instance.delete()


class AnimalViewSet(PorOrganizacaoViewSet):
    serializer_class = AnimalSerializer

    def get_queryset(self):
        qs = animais_permitidos(self.request.user).order_by("nome")
        for campo in ("especie", "situacao"):
            valor = self.request.query_params.get(campo)
            if valor:
                qs = qs.filter(**{campo: valor})
        return qs

    def checar_exclusao(self, instance):
        return motivo_bloqueio_exclusao_animal(instance)


class RegistroSaudeViewSet(viewsets.ModelViewSet):
    serializer_class = RegistroSaudeSerializer

    def get_queryset(self):
        qs = registros_permitidos(self.request.user).order_by("-data", "-id")
        for campo, filtro in (("tipo", "tipo"), ("animal", "animal_id"), ("status", "status")):
            valor = self.request.query_params.get(campo)
            if valor:
                qs = qs.filter(**{filtro: valor})
        return qs


class VoluntarioViewSet(PorOrganizacaoViewSet):
    serializer_class = VoluntarioSerializer

    def get_queryset(self):
        qs = voluntarios_permitidos(self.request.user).order_by("nome")
        for campo in ("area", "status"):
            valor = self.request.query_params.get(campo)
            if valor:
                qs = qs.filter(**{campo: valor})
        return qs


class LarTemporarioViewSet(PorOrganizacaoViewSet):
    serializer_class = LarTemporarioSerializer

    def get_queryset(self):
        return lares_permitidos(self.request.user).order_by("responsavel")

    def checar_exclusao(self, instance):
        return motivo_bloqueio_exclusao_lar(instance)


class AcolhimentoViewSet(viewsets.ModelViewSet):
    serializer_class = AcolhimentoSerializer

    def get_queryset(self):
        qs = acolhimentos_permitidos(self.request.user).order_by("-data_entrada", "-id")
        for campo, filtro in (("status", "status"), ("animal", "animal_id"), ("lar", "lar_id")):
            valor = self.request.query_params.get(campo)
            if valor:
                qs = qs.filter(**{filtro: valor})
        return qs


@extend_schema(responses=OpenApiTypes.OBJECT)
@api_view(["GET"])
def buscar_cep(request, cep):
    chave = f"cep-api:{request.user.pk}"
    cache.add(chave, 0, timeout=60)
    try:
        usos = cache.incr(chave)
    except ValueError:
        usos = 1
    if usos > settings.CEP_LIMITE_POR_MINUTO:
        return Response({"erro": "Muitas consultas. Aguarde um minuto."}, status=429)
    try:
        dados = consultar_cep(cep)
    except CepError as erro:
        return Response({"erro": str(erro)}, status=400)
    return Response(dados)


@extend_schema(responses=OpenApiTypes.OBJECT)
@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def eu(request):
    """Dados do usuário logado (útil para um front-end separado)."""
    perfil = perfil_de(request.user)
    return Response(
        {
            "nome": request.user.get_full_name() or request.user.username,
            "email": request.user.email,
            "tipo": "admin" if eh_admin(request.user) else "ong",
            "responsavel": bool(perfil and perfil.responsavel),
            "organizacao": perfil.organizacao.nome if perfil and perfil.organizacao_id else None,
        }
    )
