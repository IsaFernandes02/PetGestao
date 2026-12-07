import re

from django.core.exceptions import ValidationError


def somente_digitos(valor):
    return re.sub(r"\D", "", valor or "")


def validar_telefone(valor):
    """Telefone brasileiro com DDD: 10 (fixo) ou 11 (celular) dígitos. Campo vazio passa (use required)."""
    if not valor:
        return
    digitos = somente_digitos(valor)
    if len(digitos) not in (10, 11):
        raise ValidationError("Informe o telefone com DDD, ex.: (61) 99999-9999.")


def validar_cnpj(valor):
    """Valida o CNPJ pelos dígitos verificadores. Campo vazio passa (CNPJ é opcional)."""
    if not valor:
        return
    cnpj = somente_digitos(valor)
    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        raise ValidationError("CNPJ inválido.")

    def digito(base, pesos):
        soma = sum(int(n) * p for n, p in zip(base, pesos))
        resto = soma % 11
        return "0" if resto < 2 else str(11 - resto)

    d1 = digito(cnpj[:12], [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    d2 = digito(cnpj[:12] + d1, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    if cnpj[12:] != d1 + d2:
        raise ValidationError("CNPJ inválido.")


def validar_cep(valor):
    if not valor:
        return
    if len(somente_digitos(valor)) != 8:
        raise ValidationError("CEP inválido. Digite 8 números.")


def validar_uf(valor):
    if valor and not re.fullmatch(r"[A-Za-z]{2}", valor):
        raise ValidationError("Use a sigla do estado com 2 letras (ex.: DF).")
