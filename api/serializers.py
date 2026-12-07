from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from animais.models import Animal
from core.escopo import animais_permitidos, lares_permitidos
from lar_temporario.models import Acolhimento, LarTemporario
from lar_temporario.regras import validar_acolhimento
from organizacoes.models import Organizacao
from petcare.models import RegistroSaude
from voluntpet.models import Voluntario


class EscopoSerializer(serializers.ModelSerializer):
    """Restringe os campos de relação (animal, lar...) ao que o usuário logado pode ver."""

    limites = {}

    def get_fields(self):
        campos = super().get_fields()
        request = self.context.get("request")
        if request is not None:
            for nome, obter in self.limites.items():
                if nome in campos:
                    campos[nome].queryset = obter(request.user)
        return campos


class OrganizacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organizacao
        fields = [
            "id", "nome", "tipo", "cnpj", "email", "telefone",
            "cep", "rua", "numero", "bairro", "cidade", "estado", "criado_em",
        ]
        read_only_fields = ["criado_em"]


class AnimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Animal
        fields = [
            "id", "organizacao", "nome", "especie", "raca", "sexo", "porte",
            "idade_meses", "situacao", "observacoes", "criado_em",
        ]
        read_only_fields = ["criado_em"]
        extra_kwargs = {"organizacao": {"required": False}}

    def validate_situacao(self, situacao):
        ativo = bool(self.instance) and self.instance.acolhimentos.filter(status="ativo").exists()
        if ativo and situacao != "lar_temporario":
            raise serializers.ValidationError("O animal está em lar temporário. Finalize o acolhimento antes.")
        if not ativo and situacao == "lar_temporario":
            raise serializers.ValidationError("Registre um acolhimento para colocar o animal em lar temporário.")
        return situacao


class RegistroSaudeSerializer(EscopoSerializer):
    limites = {"animal": animais_permitidos}

    class Meta:
        model = RegistroSaude
        fields = [
            "id", "animal", "tipo", "descricao", "data", "data_retorno",
            "responsavel", "status", "observacoes", "criado_em",
        ]
        read_only_fields = ["criado_em"]

    def validate(self, dados):
        data = dados.get("data", getattr(self.instance, "data", None))
        retorno = dados.get("data_retorno", getattr(self.instance, "data_retorno", None))
        if data and retorno and retorno < data:
            raise serializers.ValidationError({"data_retorno": "O retorno não pode ser antes da data do registro."})
        return dados


class VoluntarioSerializer(serializers.ModelSerializer):
    disponibilidade = serializers.ListField(
        child=serializers.ChoiceField(choices=Voluntario.DIAS), allow_empty=False
    )

    class Meta:
        model = Voluntario
        fields = [
            "id", "organizacao", "nome", "email", "telefone", "area", "habilidades",
            "disponibilidade", "periodo", "status", "observacoes", "criado_em",
        ]
        read_only_fields = ["criado_em"]
        extra_kwargs = {"organizacao": {"required": False}}


class LarTemporarioSerializer(serializers.ModelSerializer):
    vagas = serializers.IntegerField(read_only=True)

    class Meta:
        model = LarTemporario
        fields = [
            "id", "organizacao", "responsavel", "telefone", "email", "cep", "rua", "numero", "bairro",
            "cidade", "estado", "capacidade", "tipo_animais", "status", "observacoes", "vagas", "criado_em",
        ]
        read_only_fields = ["criado_em"]
        extra_kwargs = {"organizacao": {"required": False}, "capacidade": {"min_value": 1, "max_value": 100}}

    def validate(self, dados):
        if self.instance:
            ocupados = self.instance.acolhimentos.filter(status="ativo").count()
            if dados.get("capacidade", self.instance.capacidade) < ocupados:
                raise serializers.ValidationError({"capacidade": f"O lar já acolhe {ocupados} animal(is)."})
            if dados.get("status") == "inativo" and ocupados:
                raise serializers.ValidationError({"status": "Finalize os acolhimentos antes de inativar o lar."})
        return dados


class AcolhimentoSerializer(EscopoSerializer):
    limites = {"animal": animais_permitidos, "lar": lares_permitidos}

    class Meta:
        model = Acolhimento
        fields = ["id", "animal", "lar", "data_entrada", "previsao_saida", "status", "observacoes", "criado_em"]
        read_only_fields = ["criado_em"]

    def validate(self, dados):
        atual = self.instance
        pegar = lambda nome: dados.get(nome, getattr(atual, nome, None))  # noqa: E731
        try:
            validar_acolhimento(
                pegar("animal"), pegar("lar"), pegar("status") or "ativo",
                pegar("data_entrada"), pegar("previsao_saida"), atual,
            )
        except DjangoValidationError as erro:
            raise serializers.ValidationError(erro.message_dict)
        return dados
