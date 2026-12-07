"""
Regras de negócio do Lar Temporário.

Ficam aqui (e não nos formulários) para valer igualmente no site e na API.
Cada função levanta `django.core.exceptions.ValidationError` com um dicionário campo -> mensagem.
"""

from django.core.exceptions import ValidationError


def ocupacao_ativa(lar, excluindo=None):
    qs = lar.acolhimentos.filter(status="ativo")
    if excluindo is not None and excluindo.pk:
        qs = qs.exclude(pk=excluindo.pk)
    return qs.count()


def validar_acolhimento(animal, lar, status, data_entrada, previsao_saida, instancia=None):
    erros = {}

    if animal is not None and lar is not None and animal.organizacao_id != lar.organizacao_id:
        erros["lar"] = "O animal e o lar temporário precisam ser da mesma organização."

    if data_entrada and previsao_saida and previsao_saida < data_entrada:
        erros["previsao_saida"] = "A previsão de saída não pode ser antes da data de entrada."

    if status == "ativo" and animal is not None and lar is not None and "lar" not in erros:
        if animal.situacao == "adotado":
            erros["animal"] = "Este animal já foi adotado e não pode ser acolhido."

        outros = animal.acolhimentos.filter(status="ativo")
        if instancia is not None and instancia.pk:
            outros = outros.exclude(pk=instancia.pk)
        if "animal" not in erros and outros.exists():
            erros["animal"] = "Este animal já possui um acolhimento ativo. Finalize-o antes de registrar outro."

        if lar.status == "inativo":
            ja_ativo_aqui = instancia is not None and instancia.pk and instancia.lar_id == lar.pk and instancia.status == "ativo"
            if not ja_ativo_aqui:
                erros["lar"] = "Este lar temporário está inativo e não pode receber animais."

        if "lar" not in erros and ocupacao_ativa(lar, excluindo=instancia) >= lar.capacidade:
            erros["lar"] = "Este lar não tem vagas disponíveis."

    if erros:
        raise ValidationError(erros)


def sincronizar_situacao_animal(animal):
    """Mantém a situação do animal coerente com seus acolhimentos."""
    animal.refresh_from_db(fields=["situacao"])
    tem_ativo = animal.acolhimentos.filter(status="ativo").exists()
    if tem_ativo and animal.situacao != "lar_temporario":
        animal.situacao = "lar_temporario"
        animal.save(update_fields=["situacao"])
    elif not tem_ativo and animal.situacao == "lar_temporario":
        animal.situacao = "abrigado"
        animal.save(update_fields=["situacao"])


def motivo_bloqueio_exclusao_lar(lar):
    if lar.acolhimentos.filter(status="ativo").exists():
        return "Este lar possui animais acolhidos no momento. Finalize os acolhimentos antes de excluí-lo."
    return None


def motivo_bloqueio_exclusao_animal(animal):
    if animal.acolhimentos.filter(status="ativo").exists():
        return "Este animal está em um lar temporário. Finalize o acolhimento antes de excluí-lo."
    return None
