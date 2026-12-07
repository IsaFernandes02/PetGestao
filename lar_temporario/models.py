from django.db import models

from core.models import EnderecoMixin


class LarTemporario(EnderecoMixin):
    TIPOS_ANIMAL = [("caes", "Cães"), ("gatos", "Gatos"), ("ambos", "Cães e gatos"), ("outros", "Outros")]
    STATUS = [("disponivel", "Disponível"), ("inativo", "Inativo")]

    organizacao = models.ForeignKey(
        "organizacoes.Organizacao", on_delete=models.PROTECT, related_name="lares", verbose_name="Organização"
    )
    responsavel = models.CharField("Nome do responsável", max_length=120)
    telefone = models.CharField(max_length=20)
    email = models.EmailField("E-mail", max_length=150, blank=True)
    capacidade = models.PositiveIntegerField("Capacidade máxima de animais", default=1)
    tipo_animais = models.CharField("Tipo de animal aceito", max_length=10, choices=TIPOS_ANIMAL, default="ambos")
    status = models.CharField("Situação", max_length=12, choices=STATUS, default="disponivel")
    observacoes = models.TextField("Observações", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["responsavel"]
        verbose_name = "Lar temporário"
        verbose_name_plural = "Lares temporários"

    def __str__(self):
        return f"Lar de {self.responsavel}"

    def ocupacao(self):
        # Se a listagem já anotou `ocupados`, usa; senão conta.
        ocupados = getattr(self, "ocupados", None)
        if ocupados is None:
            ocupados = self.acolhimentos.filter(status="ativo").count()
        return ocupados

    @property
    def vagas(self):
        return max(self.capacidade - self.ocupacao(), 0)

    @property
    def situacao_exibida(self):
        """Inativo, Ocupado (sem vagas) ou Disponível."""
        if self.status == "inativo":
            return ("inativo", "Inativo")
        if self.vagas == 0:
            return ("ocupado", "Ocupado")
        return ("disponivel", "Disponível")


class Acolhimento(models.Model):
    STATUS = [("ativo", "Ativo"), ("finalizado", "Finalizado"), ("cancelado", "Cancelado")]

    animal = models.ForeignKey("animais.Animal", on_delete=models.CASCADE, related_name="acolhimentos")
    lar = models.ForeignKey(LarTemporario, on_delete=models.CASCADE, related_name="acolhimentos", verbose_name="Lar temporário")
    data_entrada = models.DateField("Data de entrada")
    previsao_saida = models.DateField("Previsão de saída", null=True, blank=True)
    status = models.CharField("Situação", max_length=10, choices=STATUS, default="ativo")
    observacoes = models.TextField("Observações", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data_entrada", "-id"]
        verbose_name = "Acolhimento"
        verbose_name_plural = "Acolhimentos"

    def __str__(self):
        return f"{self.animal.nome} em {self.lar}"

    def save(self, *args, **kwargs):
        from animais.models import Animal

        from .regras import sincronizar_situacao_animal

        # Se o acolhimento mudou de animal, o animal antigo também precisa ser sincronizado.
        animal_antigo_id = None
        if self.pk:
            animal_antigo_id = Acolhimento.objects.filter(pk=self.pk).values_list("animal_id", flat=True).first()
        super().save(*args, **kwargs)
        sincronizar_situacao_animal(self.animal)
        if animal_antigo_id and animal_antigo_id != self.animal_id:
            antigo = Animal.objects.filter(pk=animal_antigo_id).first()
            if antigo:
                sincronizar_situacao_animal(antigo)

    def delete(self, *args, **kwargs):
        animal = self.animal
        resultado = super().delete(*args, **kwargs)
        from .regras import sincronizar_situacao_animal

        sincronizar_situacao_animal(animal)
        return resultado
