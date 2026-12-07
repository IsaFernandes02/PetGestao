from datetime import date

from django.db import models


class Animal(models.Model):
    ESPECIES = [("cao", "Cão"), ("gato", "Gato"), ("outro", "Outro")]
    SEXOS = [("femea", "Fêmea"), ("macho", "Macho"), ("nao_identificado", "Não identificado")]
    PORTES = [("pequeno", "Pequeno"), ("medio", "Médio"), ("grande", "Grande")]
    SITUACOES = [
        ("abrigado", "Disponível para adoção"),
        ("em_tratamento", "Em tratamento"),
        ("lar_temporario", "Em lar temporário"),
        ("adotado", "Adotado"),
    ]

    organizacao = models.ForeignKey(
        "organizacoes.Organizacao",
        on_delete=models.PROTECT,
        related_name="animais",
        verbose_name="Organização",
    )
    nome = models.CharField(max_length=100)
    especie = models.CharField("Espécie", max_length=10, choices=ESPECIES)
    raca = models.CharField("Raça", max_length=100, blank=True)
    sexo = models.CharField(max_length=20, choices=SEXOS, default="nao_identificado")
    porte = models.CharField(max_length=10, choices=PORTES, blank=True)
    idade_meses = models.PositiveIntegerField("Idade (em meses)", null=True, blank=True)
    situacao = models.CharField("Situação", max_length=20, choices=SITUACOES, default="abrigado")
    observacoes = models.TextField("Observações", blank=True)
    adotado_em = models.DateField(null=True, blank=True, editable=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        # Guarda a data da adoção (usada nos gráficos do dashboard).
        if self.situacao == "adotado" and self.adotado_em is None:
            self.adotado_em = date.today()
        elif self.situacao != "adotado":
            self.adotado_em = None
        super().save(*args, **kwargs)

    @property
    def idade_texto(self):
        meses = self.idade_meses
        if meses is None:
            return "Não informada"
        anos, resto = divmod(meses, 12)
        partes = []
        if anos:
            partes.append(f"{anos} ano" + ("s" if anos > 1 else ""))
        if resto:
            partes.append(f"{resto} " + ("mês" if resto == 1 else "meses"))
        return " e ".join(partes) if partes else "Menos de 1 mês"
