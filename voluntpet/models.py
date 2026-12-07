from django.db import models


class Voluntario(models.Model):
    AREAS = [
        ("cuidados", "Cuidados com animais"),
        ("resgate", "Resgate"),
        ("eventos", "Eventos"),
        ("administrativo", "Administrativo"),
        ("divulgacao", "Divulgação"),
        ("transporte", "Transporte"),
        ("outros", "Outros"),
    ]
    DIAS = [
        ("seg", "Segunda"),
        ("ter", "Terça"),
        ("qua", "Quarta"),
        ("qui", "Quinta"),
        ("sex", "Sexta"),
        ("sab", "Sábado"),
        ("dom", "Domingo"),
    ]
    PERIODOS = [("manha", "Manhã"), ("tarde", "Tarde"), ("noite", "Noite"), ("flexivel", "Flexível")]
    STATUS = [("ativo", "Ativo"), ("inativo", "Inativo")]

    organizacao = models.ForeignKey(
        "organizacoes.Organizacao", on_delete=models.PROTECT, related_name="voluntarios", verbose_name="Organização"
    )
    nome = models.CharField("Nome completo", max_length=120)
    email = models.EmailField("E-mail", max_length=150)
    telefone = models.CharField(max_length=20)
    area = models.CharField("Área de atuação", max_length=20, choices=AREAS)
    habilidades = models.TextField("Habilidades e experiências", blank=True, max_length=500)
    disponibilidade = models.JSONField("Disponibilidade", default=list, blank=True)
    periodo = models.CharField("Período disponível", max_length=10, choices=PERIODOS)
    status = models.CharField("Situação", max_length=10, choices=STATUS, default="ativo")
    observacoes = models.TextField("Observações", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Voluntário"
        verbose_name_plural = "Voluntários"

    def __str__(self):
        return self.nome

    @property
    def dias_texto(self):
        nomes = dict(self.DIAS)
        return [nomes[d] for d in (self.disponibilidade or []) if d in nomes]
