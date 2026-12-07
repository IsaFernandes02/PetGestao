from django.db import models


class EnderecoMixin(models.Model):
    """Campos de endereço reutilizados (Organização e Lar Temporário). O CEP preenche o resto via ViaCEP."""

    cep = models.CharField("CEP", max_length=9, blank=True)
    rua = models.CharField("Rua", max_length=150, blank=True)
    numero = models.CharField("Número", max_length=20, blank=True)
    bairro = models.CharField("Bairro", max_length=100, blank=True)
    cidade = models.CharField("Cidade", max_length=100, blank=True)
    estado = models.CharField("UF", max_length=2, blank=True)

    class Meta:
        abstract = True

    @property
    def endereco_resumo(self):
        partes = [
            " ".join(p for p in [self.rua, self.numero] if p),
            self.bairro,
            "/".join(p for p in [self.cidade, self.estado] if p),
        ]
        return ", ".join(p for p in partes if p)
