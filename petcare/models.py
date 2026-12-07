from django.db import models


class RegistroSaude(models.Model):
    TIPOS = [
        ("vacina", "Vacina"),
        ("consulta", "Consulta"),
        ("medicamento", "Medicamento"),
        ("retorno", "Retorno"),
    ]
    STATUS = [("pendente", "Pendente"), ("concluido", "Concluído")]

    animal = models.ForeignKey(
        "animais.Animal",
        on_delete=models.CASCADE,
        related_name="registros_saude",
    )
    tipo = models.CharField("Tipo de cuidado", max_length=15, choices=TIPOS)
    descricao = models.CharField("Descrição", max_length=150)
    data = models.DateField("Data do cuidado")
    data_retorno = models.DateField("Próximo cuidado", null=True, blank=True)
    responsavel = models.CharField("Responsável / profissional", max_length=120, blank=True)
    status = models.CharField("Situação", max_length=10, choices=STATUS, default="pendente")
    observacoes = models.TextField("Observações", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data", "-id"]
        verbose_name = "Registro de saúde"
        verbose_name_plural = "Registros de saúde"

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.animal.nome}"
