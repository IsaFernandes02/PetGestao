from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from ajudapet.models import Doador, Movimentacao, Produto
from animais.models import Animal
from contas.models import Perfil
from lar_temporario.models import Acolhimento, LarTemporario
from organizacoes.models import Organizacao
from petcare.models import RegistroSaude
from voluntpet.models import Voluntario

Usuario = get_user_model()
SENHA = "Senha@Forte123"


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BaseTestCase(TestCase):
    """Cria duas ONGs com dados, um administrador da plataforma e usuários de cada ONG."""

    @classmethod
    def setUpTestData(cls):
        cls.hoje = timezone.localdate()
        cls.org_a = Organizacao.objects.create(nome="ONG A", email="a@a.org", telefone="(61) 99999-0001")
        cls.org_b = Organizacao.objects.create(nome="ONG B", email="b@b.org", telefone="(61) 99999-0002")

        cls.admin = cls._usuario("admin@x.com", "Admin", "admin", None, superuser=True)
        cls.user_a = cls._usuario("a@x.com", "Ana Responsável", "ong", cls.org_a, responsavel=True)
        cls.colab_a = cls._usuario("colab@x.com", "Colaborador A", "ong", cls.org_a)
        cls.user_b = cls._usuario("b@x.com", "Bia B", "ong", cls.org_b, responsavel=True)

        cls.animal_a = Animal.objects.create(organizacao=cls.org_a, nome="Mel", especie="cao", sexo="femea")
        cls.animal_a2 = Animal.objects.create(organizacao=cls.org_a, nome="Thor", especie="cao")
        cls.animal_b = Animal.objects.create(organizacao=cls.org_b, nome="Fantasma", especie="gato")

        cls.registro_a = RegistroSaude.objects.create(animal=cls.animal_a, tipo="vacina", descricao="Antirrábica", data=cls.hoje)
        cls.registro_b = RegistroSaude.objects.create(animal=cls.animal_b, tipo="consulta", descricao="Rotina B", data=cls.hoje)

        cls.produto_a = Produto.objects.create(organizacao=cls.org_a, nome="Ração A", categoria="racao", estoque_minimo=5)
        cls.produto_b = Produto.objects.create(organizacao=cls.org_b, nome="Ração B", categoria="racao")
        cls.entrada_a = Movimentacao.objects.create(produto=cls.produto_a, tipo="entrada", quantidade=10, data=cls.hoje)
        cls.doador_a = Doador.objects.create(organizacao=cls.org_a, nome="Doador A")
        cls.doador_b = Doador.objects.create(organizacao=cls.org_b, nome="Doador B")

        cls.vol_a = Voluntario.objects.create(
            organizacao=cls.org_a, nome="Vol A", email="v@a.com", telefone="(61) 99999-1111",
            area="resgate", disponibilidade=["seg"], periodo="manha",
        )
        cls.vol_b = Voluntario.objects.create(
            organizacao=cls.org_b, nome="Vol B", email="v@b.com", telefone="(61) 99999-2222",
            area="eventos", disponibilidade=["ter"], periodo="tarde",
        )

        cls.lar_a = LarTemporario.objects.create(organizacao=cls.org_a, responsavel="Lar A", telefone="(61) 99999-3333", capacidade=1)
        cls.lar_b = LarTemporario.objects.create(organizacao=cls.org_b, responsavel="Lar B", telefone="(61) 99999-4444", capacidade=2)

    @classmethod
    def _usuario(cls, email, nome, tipo, org, responsavel=False, superuser=False):
        u = Usuario.objects.create_user(username=email, email=email, password=SENHA, first_name=nome, is_superuser=superuser, is_staff=superuser)
        Perfil.objects.create(usuario=u, tipo=tipo, organizacao=org, responsavel=responsavel)
        return u

    def entrar(self, usuario):
        self.client.logout()
        self.assertTrue(self.client.login(username=usuario.username, password=SENHA))

    def acolher(self, animal=None, lar=None, status="ativo", **extra):
        return Acolhimento.objects.create(
            animal=animal or self.animal_a, lar=lar or self.lar_a, data_entrada=self.hoje, status=status, **extra
        )

    def amanha(self, dias=1):
        return self.hoje + timedelta(days=dias)
