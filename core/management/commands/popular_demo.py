"""
Cria dados de demonstração (duas ONGs, usuários e registros em todos os módulos).

    python manage.py popular_demo                  # gera uma senha aleatória e mostra no final
    python manage.py popular_demo --senha MinhaSenha123

Use só em desenvolvimento/apresentação. Rodar de novo não duplica nada.
"""

import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from ajudapet.models import Doador, Movimentacao, Produto
from animais.models import Animal
from contas.models import Perfil
from lar_temporario.models import Acolhimento, LarTemporario
from organizacoes.models import Organizacao
from petcare.models import RegistroSaude
from voluntpet.models import Voluntario

Usuario = get_user_model()


class Command(BaseCommand):
    help = "Cria dados de demonstração para apresentar o sistema."

    def add_arguments(self, parser):
        parser.add_argument("--senha", help="Senha dos usuários de demonstração (padrão: gerada aleatoriamente).")

    @transaction.atomic
    def handle(self, *args, **opcoes):
        senha = opcoes.get("senha") or secrets.token_urlsafe(9)
        hoje = timezone.localdate()

        def usuario(email, nome, tipo, org=None, responsavel=False, superuser=False):
            u, criado = Usuario.objects.get_or_create(
                username=email, defaults={"email": email, "first_name": nome, "is_staff": superuser, "is_superuser": superuser}
            )
            if criado:
                u.set_password(senha)
                u.save()
            Perfil.objects.get_or_create(
                usuario=u, defaults={"tipo": tipo, "organizacao": org, "responsavel": responsavel}
            )
            return u

        usuario("admin@petgestao.local", "Administrador PetGestão", "admin", superuser=True)

        if Organizacao.objects.filter(nome="Patas Amigas").exists():
            self.stdout.write("Os dados de demonstração já existem. Nada foi duplicado.")
        else:
            org = Organizacao.objects.create(
                nome="Patas Amigas", tipo="ong", cnpj="11.222.333/0001-81", email="contato@patasamigas.org",
                telefone="(61) 99999-0000", cep="70040-010", rua="Esplanada dos Ministérios", numero="100",
                bairro="Zona Cívico-Administrativa", cidade="Brasília", estado="DF",
            )
            outra = Organizacao.objects.create(nome="Lar dos Bichos", tipo="protetor", email="lar@bichos.org", telefone="(61) 98888-0000", cidade="Taguatinga", estado="DF")
            usuario("ong@demo.com", "Mariana Oliveira", "ong", org, responsavel=True)
            usuario("colaborador@demo.com", "Lucas Santos", "ong", org)
            usuario("outra@demo.com", "Beatriz Lima", "ong", outra, responsavel=True)

            def animal(nome, especie, raca, sexo, porte, meses, situacao, o=org, obs=""):
                return Animal.objects.create(
                    organizacao=o, nome=nome, especie=especie, raca=raca, sexo=sexo, porte=porte,
                    idade_meses=meses, situacao=situacao, observacoes=obs,
                )

            mel = animal("Mel", "cao", "Labrador", "femea", "grande", 24, "abrigado", obs="Dócil e brincalhona.")
            thor = animal("Thor", "cao", "Sem raça definida", "macho", "medio", 48, "em_tratamento")
            luna = animal("Luna", "gato", "Sem raça definida", "femea", "pequeno", 12, "abrigado")
            simba = animal("Simba", "gato", "Persa", "macho", "pequeno", 36, "abrigado")
            bob = animal("Bob", "cao", "Poodle", "macho", "pequeno", 60, "abrigado")
            bob.situacao = "adotado"
            bob.save()
            nina = animal("Nina", "gato", "Siamês", "femea", "pequeno", 8, "abrigado")
            rex = animal("Rex", "cao", "Pastor Alemão", "macho", "grande", 30, "abrigado")
            animal("Pipoca", "outro", "Coelho", "femea", "pequeno", 14, "abrigado")
            animal("Fantasma", "gato", "Sem raça definida", "macho", "pequeno", 20, "abrigado", o=outra)
            animal("Estrela", "cao", "Vira-lata", "femea", "medio", 18, "abrigado", o=outra)

            def cuidado(a, tipo, desc, dias, retorno, status, resp=""):
                RegistroSaude.objects.create(
                    animal=a, tipo=tipo, descricao=desc, data=hoje + timedelta(days=dias),
                    data_retorno=(hoje + timedelta(days=retorno)) if retorno is not None else None,
                    status=status, responsavel=resp,
                )

            cuidado(mel, "vacina", "Vacina antirrábica", 0, 20, "concluido", "Dra. Camila")
            cuidado(thor, "consulta", "Avaliação veterinária", 0, 3, "pendente", "Dr. Roberto")
            cuidado(luna, "medicamento", "Vermífugo", -2, 5, "pendente", "Dra. Camila")
            cuidado(simba, "retorno", "Retorno para avaliação", -5, 2, "pendente", "Dr. Roberto")
            cuidado(bob, "consulta", "Consulta de rotina", -10, None, "concluido", "Dra. Camila")
            cuidado(nina, "vacina", "V4 - primeira dose", -20, -3, "pendente", "Dra. Camila")

            def produto(nome, cat, un, minimo, entrada, doador=None):
                p = Produto.objects.create(organizacao=org, nome=nome, categoria=cat, unidade=un, estoque_minimo=minimo)
                Movimentacao.objects.create(produto=p, tipo="entrada", quantidade=entrada, doador=doador, data=hoje - timedelta(days=3), observacao="Estoque inicial")
                return p

            maria = Doador.objects.create(organizacao=org, nome="Maria Oliveira", telefone="(61) 97777-1111", email="maria@email.com")
            petshop = Doador.objects.create(organizacao=org, nome="Pet Shop Amigo", telefone="(61) 3333-2222")
            racao_c = produto("Ração para cães", "racao", "kg", 10, 35, maria)
            racao_g = produto("Ração para gatos", "racao", "kg", 10, 14, petshop)
            Movimentacao.objects.create(produto=racao_g, tipo="saida", quantidade=8, data=hoje - timedelta(days=1), observacao="Consumo semanal")
            produto("Shampoo veterinário", "higiene", "un", 5, 12, petshop)
            antis = produto("Antisséptico", "medicamentos", "un", 5, 8)
            Movimentacao.objects.create(produto=antis, tipo="saida", quantidade=5, data=hoje, observacao="Curativos")
            produto("Coleiras", "acessorios", "un", 5, 18, maria)
            Movimentacao.objects.create(produto=racao_c, tipo="entrada", quantidade=20, doador=maria, data=hoje, observacao="Doação recebida")

            def voluntario(nome, area, dias, periodo, status="ativo"):
                Voluntario.objects.create(
                    organizacao=org, nome=nome, email=f"{nome.split()[0].lower()}@email.com", telefone="(61) 99999-1111",
                    area=area, disponibilidade=dias, periodo=periodo, status=status, habilidades="Experiência com animais.",
                )

            voluntario("Mariana Souza", "cuidados", ["seg", "qua", "sab"], "manha")
            voluntario("Lucas Almeida", "resgate", ["sex", "sab"], "tarde")
            voluntario("Ana Costa", "divulgacao", ["ter", "qui"], "noite")
            voluntario("Pedro Almeida", "eventos", ["dom"], "flexivel", "inativo")
            voluntario("Beatriz Lima", "administrativo", ["seg", "ter"], "tarde")

            lar1 = LarTemporario.objects.create(
                organizacao=org, responsavel="Carla Mendes", telefone="(61) 99999-1111", email="carla@email.com",
                cidade="Brasília", bairro="Asa Norte", estado="DF", capacidade=3, tipo_animais="ambos",
            )
            lar2 = LarTemporario.objects.create(
                organizacao=org, responsavel="Roberto Dias", telefone="(61) 99999-2222", cidade="Taguatinga",
                estado="DF", capacidade=1, tipo_animais="caes",
            )
            LarTemporario.objects.create(
                organizacao=org, responsavel="Paula Rocha", telefone="(61) 99999-3333", cidade="Ceilândia",
                estado="DF", capacidade=2, tipo_animais="gatos", status="inativo",
            )
            Acolhimento.objects.create(animal=rex, lar=lar2, data_entrada=hoje - timedelta(days=5), previsao_saida=hoje + timedelta(days=30))
            Acolhimento.objects.create(animal=luna, lar=lar1, data_entrada=hoje - timedelta(days=2), previsao_saida=hoje + timedelta(days=20))

            self.stdout.write(self.style.SUCCESS("Dados de demonstração criados."))

        self.stdout.write("")
        self.stdout.write("Usuários de demonstração (login por e-mail):")
        for email in ("admin@petgestao.local", "ong@demo.com", "colaborador@demo.com", "outra@demo.com"):
            self.stdout.write(f"  {email}")
        if not opcoes.get("senha"):
            self.stdout.write(f"Senha (gerada agora, anote): {senha}")
        else:
            self.stdout.write("Senha: a que você informou em --senha.")
