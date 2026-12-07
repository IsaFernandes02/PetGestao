import secrets

from django.db import models

from core.models import EnderecoMixin

ALFABETO_CONVITE = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0/O/1/I para evitar confusão ao digitar


def gerar_codigo_convite():
    return "".join(secrets.choice(ALFABETO_CONVITE) for _ in range(8))


class Organizacao(EnderecoMixin):
    TIPOS = [
        ("ong", "ONG"),
        ("protetor", "Protetor independente"),
        ("instituicao", "Instituição"),
        ("outro", "Outro"),
    ]

    nome = models.CharField(max_length=150)
    tipo = models.CharField(max_length=15, choices=TIPOS, default="ong")
    cnpj = models.CharField("CNPJ", max_length=18, blank=True)
    email = models.EmailField("E-mail", blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    codigo_convite = models.CharField(max_length=12, unique=True, default=gerar_codigo_convite, editable=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Organização"
        verbose_name_plural = "Organizações"

    def __str__(self):
        return self.nome

    def renovar_convite(self):
        self.codigo_convite = gerar_codigo_convite()
        self.save(update_fields=["codigo_convite"])
