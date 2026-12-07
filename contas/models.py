from django.conf import settings
from django.db import models


class Perfil(models.Model):
    TIPOS = [
        ("admin", "Administrador da plataforma"),
        ("ong", "Usuário de ONG"),
    ]

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=10, choices=TIPOS, default="ong")
    organizacao = models.ForeignKey(
        "organizacoes.Organizacao",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="membros",
    )
    # Quem cadastrou a ONG é o responsável: pode editar os dados da organização e convidar colaboradores.
    responsavel = models.BooleanField(default=False)
    telefone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.usuario.username} ({self.get_tipo_display()})"

    @property
    def eh_admin(self):
        return self.tipo == "admin"
