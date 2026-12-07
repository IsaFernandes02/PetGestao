from datetime import date

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Case, F, IntegerField, Sum, Value, When


class Doador(models.Model):
    organizacao = models.ForeignKey(
        "organizacoes.Organizacao", on_delete=models.PROTECT, related_name="doadores", verbose_name="Organização"
    )
    nome = models.CharField(max_length=150)
    telefone = models.CharField(max_length=20, blank=True)
    email = models.EmailField("E-mail", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]
        verbose_name_plural = "Doadores"

    def __str__(self):
        return self.nome


class ProdutoQuerySet(models.QuerySet):
    def com_saldo(self):
        """Anota `saldo_calc` (entradas - saídas) numa única consulta, evitando N+1 na listagem."""
        return self.annotate(
            saldo_calc=Sum(
                Case(
                    When(movimentacoes__tipo="entrada", then=F("movimentacoes__quantidade")),
                    When(movimentacoes__tipo="saida", then=-F("movimentacoes__quantidade")),
                    default=Value(0),
                    output_field=IntegerField(),
                )
            )
        )


class Produto(models.Model):
    CATEGORIAS = [
        ("racao", "Ração"),
        ("medicamentos", "Medicamentos"),
        ("acessorios", "Acessórios"),
        ("higiene", "Higiene"),
        ("outros", "Outros"),
    ]
    UNIDADES = [("un", "Unidade"), ("kg", "Quilo"), ("l", "Litro"), ("pct", "Pacote"), ("cx", "Caixa")]

    organizacao = models.ForeignKey(
        "organizacoes.Organizacao", on_delete=models.PROTECT, related_name="produtos", verbose_name="Organização"
    )
    nome = models.CharField("Nome do produto", max_length=100)
    categoria = models.CharField(max_length=15, choices=CATEGORIAS, default="outros")
    unidade = models.CharField(max_length=5, choices=UNIDADES, default="un")
    estoque_minimo = models.PositiveIntegerField("Estoque mínimo", default=0)
    observacoes = models.TextField("Observações", blank=True)

    objects = ProdutoQuerySet.as_manager()

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def saldo(self, excluindo=None):
        qs = self.movimentacoes.all()
        if excluindo is not None and excluindo.pk:
            qs = qs.exclude(pk=excluindo.pk)
        entradas = qs.filter(tipo="entrada").aggregate(t=Sum("quantidade"))["t"] or 0
        saidas = qs.filter(tipo="saida").aggregate(t=Sum("quantidade"))["t"] or 0
        return entradas - saidas

    @property
    def estoque_baixo(self):
        saldo = getattr(self, "saldo_calc", None)
        if saldo is None:
            saldo = self.saldo()
        return (saldo or 0) <= self.estoque_minimo


class Movimentacao(models.Model):
    TIPOS = [("entrada", "Entrada"), ("saida", "Saída")]

    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name="movimentacoes")
    tipo = models.CharField(max_length=10, choices=TIPOS)
    quantidade = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    data = models.DateField(default=date.today)
    doador = models.ForeignKey(
        Doador, on_delete=models.SET_NULL, null=True, blank=True, related_name="doacoes"
    )
    observacao = models.CharField("Observação", max_length=200, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data", "-id"]
        verbose_name = "Movimentação"
        verbose_name_plural = "Movimentações"

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.produto.nome}"
