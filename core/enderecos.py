"""Ajustes comuns a formulários com endereço (CEP + ViaCEP)."""

from django import forms

from .validadores import validar_cep, validar_uf


def preparar_endereco(form, prefixo=""):
    """Marca o campo CEP para o JavaScript consultar o ViaCEP e preencher rua/bairro/cidade/estado."""
    cep = form.fields.get(f"{prefixo}cep")
    if cep is not None:
        cep.widget.attrs.update(
            {"data-cep": "1", "inputmode": "numeric", "autocomplete": "postal-code", "placeholder": "00000-000"}
        )
        cep.validators.append(validar_cep)
        cep.help_text = "Digite o CEP e o endereço é preenchido automaticamente."
    uf = form.fields.get(f"{prefixo}estado")
    if uf is not None:
        uf.widget.attrs.update({"maxlength": "2", "style": "text-transform:uppercase", "placeholder": "DF"})
        uf.validators.append(validar_uf)


def limpar_endereco(cleaned):
    """Normaliza CEP (00000-000) e UF (maiúscula) depois da validação."""
    cep = "".join(c for c in cleaned.get("cep", "") if c.isdigit())
    if len(cep) == 8:
        cleaned["cep"] = f"{cep[:5]}-{cep[5:]}"
    if cleaned.get("estado"):
        cleaned["estado"] = cleaned["estado"].upper()
    return cleaned
