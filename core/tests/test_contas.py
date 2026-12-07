from django.contrib.auth import get_user_model
from django.core import mail  # noqa: F401
from django.urls import reverse

from contas.models import Perfil
from organizacoes.models import Organizacao

from .base import SENHA, BaseTestCase

Usuario = get_user_model()


class LoginTests(BaseTestCase):
    def test_login_por_email(self):
        r = self.client.post(reverse("login"), {"username": "a@x.com", "password": SENHA}, follow=True)
        self.assertRedirects(r, reverse("dashboard"))

    def test_login_email_com_maiusculas(self):
        r = self.client.post(reverse("login"), {"username": "A@X.COM", "password": SENHA})
        self.assertEqual(r.status_code, 302)

    def test_senha_errada_mostra_mensagem_generica(self):
        r = self.client.post(reverse("login"), {"username": "a@x.com", "password": "errada"})
        self.assertContains(r, "E-mail ou senha incorretos")

    def test_paginas_internas_exigem_login(self):
        for nome in ["dashboard", "perfil", "animais_lista", "petcare_lista", "voluntpet_lista", "lares_lista", "ajudapet_produtos_lista", "relatorio_saude"]:
            r = self.client.get(reverse(nome))
            self.assertEqual(r.status_code, 302, nome)
            self.assertIn(reverse("login"), r.url)

    def test_logout_so_por_post(self):
        self.entrar(self.user_a)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        r = self.client.post(reverse("logout"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_sem_lembrar_a_sessao_expira_ao_fechar_o_navegador(self):
        self.client.post(reverse("login"), {"username": "a@x.com", "password": SENHA})
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_com_lembrar_a_sessao_persiste(self):
        self.client.post(reverse("login"), {"username": "a@x.com", "password": SENHA, "lembrar": "on"})
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_usuario_inativo_nao_entra(self):
        self.colab_a.is_active = False
        self.colab_a.save()
        r = self.client.post(reverse("login"), {"username": "colab@x.com", "password": SENHA})
        self.assertEqual(r.status_code, 200)

    def test_landing_publica(self):
        self.assertEqual(self.client.get(reverse("landing")).status_code, 200)


class CadastroTests(BaseTestCase):
    dados_org = {
        "modo": "ong",
        "org-nome": "Nova ONG", "org-tipo": "ong", "org-cnpj": "", "org-email": "n@ong.org",
        "org-telefone": "(61) 99999-9999", "org-cep": "70040-010", "org-rua": "Rua X", "org-numero": "1",
        "org-bairro": "Centro", "org-cidade": "Brasília", "org-estado": "df",
        "adm-nome": "Responsável Novo", "adm-email": "Novo@Ong.org", "adm-senha": SENHA, "adm-confirmar_senha": SENHA,
        "termos": "on",
    }

    def test_cadastro_de_ong_cria_org_usuario_e_perfil_responsavel(self):
        r = self.client.post(reverse("cadastro"), self.dados_org)
        self.assertRedirects(r, reverse("login"))
        org = Organizacao.objects.get(nome="Nova ONG")
        self.assertEqual(org.estado, "DF")
        perfil = Perfil.objects.get(usuario__email="novo@ong.org")
        self.assertTrue(perfil.responsavel)
        self.assertEqual(perfil.organizacao, org)
        self.assertEqual(perfil.tipo, "ong")
        self.assertTrue(len(org.codigo_convite) >= 8)

    def test_usuario_recem_cadastrado_consegue_entrar(self):
        self.client.post(reverse("cadastro"), self.dados_org)
        self.assertTrue(self.client.login(username="novo@ong.org", password=SENHA))

    def test_exige_termos(self):
        dados = {**self.dados_org}
        dados.pop("termos")
        r = self.client.post(reverse("cadastro"), dados)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Organizacao.objects.filter(nome="Nova ONG").exists())

    def test_senhas_diferentes(self):
        r = self.client.post(reverse("cadastro"), {**self.dados_org, "adm-confirmar_senha": "outra"})
        self.assertContains(r, "As senhas informadas não são iguais")
        self.assertFalse(Organizacao.objects.filter(nome="Nova ONG").exists())

    def test_senha_fraca_e_recusada(self):
        r = self.client.post(reverse("cadastro"), {**self.dados_org, "adm-senha": "12345678", "adm-confirmar_senha": "12345678"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Usuario.objects.filter(email="novo@ong.org").exists())

    def test_email_duplicado_ignorando_maiusculas(self):
        r = self.client.post(reverse("cadastro"), {**self.dados_org, "adm-email": "A@X.com"})
        self.assertContains(r, "Já existe uma conta com este e-mail")

    def test_cnpj_invalido(self):
        r = self.client.post(reverse("cadastro"), {**self.dados_org, "org-cnpj": "11.111.111/1111-11"})
        self.assertContains(r, "CNPJ inválido")

    def test_cnpj_valido_aceito(self):
        r = self.client.post(reverse("cadastro"), {**self.dados_org, "org-cnpj": "11.222.333/0001-81"})
        self.assertRedirects(r, reverse("login"))

    def test_nao_cria_org_se_a_conta_for_invalida(self):
        self.client.post(reverse("cadastro"), {**self.dados_org, "adm-email": "invalido"})
        self.assertFalse(Organizacao.objects.filter(nome="Nova ONG").exists())

    def test_colaborador_entra_na_ong_pelo_codigo(self):
        r = self.client.post(
            reverse("cadastro"),
            {"modo": "colaborador", "col-codigo": self.org_a.codigo_convite.lower(), "col-nome": "Colab Novo",
             "col-email": "cn@x.com", "col-senha": SENHA, "col-confirmar_senha": SENHA, "termos": "on"},
        )
        self.assertRedirects(r, reverse("login"))
        perfil = Perfil.objects.get(usuario__email="cn@x.com")
        self.assertEqual(perfil.organizacao, self.org_a)
        self.assertFalse(perfil.responsavel)

    def test_codigo_invalido(self):
        r = self.client.post(
            reverse("cadastro"),
            {"modo": "colaborador", "col-codigo": "ZZZZZZZZ", "col-nome": "X", "col-email": "cn@x.com",
             "col-senha": SENHA, "col-confirmar_senha": SENHA, "termos": "on"},
        )
        self.assertContains(r, "Código de convite inválido")
        self.assertFalse(Usuario.objects.filter(email="cn@x.com").exists())

    def test_tentativas_de_codigo_sao_limitadas(self):
        from django.core.cache import cache

        cache.clear()
        dados = {"modo": "colaborador", "col-codigo": "ZZZZZZZZ", "col-nome": "X", "col-email": "cn@x.com",
                 "col-senha": SENHA, "col-confirmar_senha": SENHA, "termos": "on"}
        for _ in range(10):
            self.client.post(reverse("cadastro"), dados)
        r = self.client.post(reverse("cadastro"), {**dados, "col-codigo": self.org_a.codigo_convite})
        self.assertContains(r, "Muitas tentativas")
        self.assertFalse(Usuario.objects.filter(email="cn@x.com").exists())
        cache.clear()

    def test_usuario_logado_e_redirecionado(self):
        self.entrar(self.user_a)
        self.assertRedirects(self.client.get(reverse("cadastro")), reverse("dashboard"))


class PerfilTests(BaseTestCase):
    def test_editar_dados_pessoais_atualiza_login(self):
        self.entrar(self.user_a)
        r = self.client.post(reverse("perfil"), {"acao": "dados", "dados-nome": "Ana Nova", "dados-email": "ana.nova@x.com", "dados-telefone": "(61) 98888-7777"})
        self.assertRedirects(r, reverse("perfil"))
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.first_name, "Ana Nova")
        self.assertEqual(self.user_a.username, "ana.nova@x.com")
        self.assertEqual(self.user_a.perfil.telefone, "(61) 98888-7777")

    def test_email_de_outro_usuario_e_recusado(self):
        self.entrar(self.user_a)
        r = self.client.post(reverse("perfil"), {"acao": "dados", "dados-nome": "Ana", "dados-email": "b@x.com"})
        self.assertContains(r, "Já existe uma conta com este e-mail")

    def test_responsavel_edita_organizacao(self):
        self.entrar(self.user_a)
        r = self.client.post(reverse("perfil"), {"acao": "organizacao", "org-nome": "ONG A Renomeada", "org-tipo": "ong", "org-email": "a@a.org", "org-telefone": "(61) 99999-0001"})
        self.assertRedirects(r, reverse("perfil"))
        self.org_a.refresh_from_db()
        self.assertEqual(self.org_a.nome, "ONG A Renomeada")

    def test_colaborador_nao_edita_organizacao(self):
        self.entrar(self.colab_a)
        r = self.client.post(reverse("perfil"), {"acao": "organizacao", "org-nome": "Invadida", "org-tipo": "ong"})
        self.assertEqual(r.status_code, 403)
        self.org_a.refresh_from_db()
        self.assertEqual(self.org_a.nome, "ONG A")

    def test_trocar_senha_mantem_logado(self):
        self.entrar(self.user_a)
        r = self.client.post(reverse("perfil"), {"acao": "senha", "senha-old_password": SENHA, "senha-new_password1": "NovaSenha@456", "senha-new_password2": "NovaSenha@456"})
        self.assertRedirects(r, reverse("perfil"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        self.user_a.refresh_from_db()
        self.assertTrue(self.user_a.check_password("NovaSenha@456"))

    def test_senha_atual_errada(self):
        self.entrar(self.user_a)
        r = self.client.post(reverse("perfil"), {"acao": "senha", "senha-old_password": "x", "senha-new_password1": "NovaSenha@456", "senha-new_password2": "NovaSenha@456"})
        self.assertEqual(r.status_code, 200)
        self.user_a.refresh_from_db()
        self.assertTrue(self.user_a.check_password(SENHA))

    def test_responsavel_renova_codigo_de_convite(self):
        self.entrar(self.user_a)
        antigo = self.org_a.codigo_convite
        self.client.post(reverse("perfil"), {"acao": "renovar_convite"})
        self.org_a.refresh_from_db()
        self.assertNotEqual(self.org_a.codigo_convite, antigo)

    def test_colaborador_nao_renova_convite(self):
        self.entrar(self.colab_a)
        r = self.client.post(reverse("perfil"), {"acao": "renovar_convite"})
        self.assertEqual(r.status_code, 403)

    def test_responsavel_remove_colaborador(self):
        self.entrar(self.user_a)
        self.client.post(reverse("perfil"), {"acao": "remover_colaborador", "perfil_id": self.colab_a.perfil.pk})
        self.colab_a.refresh_from_db()
        self.assertFalse(self.colab_a.is_active)

    def test_nao_remove_colaborador_de_outra_ong(self):
        self.entrar(self.user_a)
        r = self.client.post(reverse("perfil"), {"acao": "remover_colaborador", "perfil_id": self.user_b.perfil.pk})
        self.assertEqual(r.status_code, 404)
        self.user_b.refresh_from_db()
        self.assertTrue(self.user_b.is_active)

    def test_nao_remove_o_responsavel(self):
        self.entrar(self.user_a)
        self.client.post(reverse("perfil"), {"acao": "remover_colaborador", "perfil_id": self.user_a.perfil.pk})
        self.user_a.refresh_from_db()
        self.assertTrue(self.user_a.is_active)


class DashboardTests(BaseTestCase):
    def test_dashboard_mostra_apenas_dados_da_propria_ong(self):
        self.entrar(self.user_a)
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.context["resumo"]["animais"], 2)
        self.assertEqual(r.context["nome_org"], "ONG A")

    def test_admin_ve_tudo(self):
        self.entrar(self.admin)
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.context["resumo"]["animais"], 3)

    def test_todos_os_periodos_funcionam(self):
        self.entrar(self.user_a)
        for p in ["week", "month", "year", "all", "invalido"]:
            self.assertEqual(self.client.get(reverse("dashboard"), {"periodo": p}).status_code, p and 200)

    def test_alerta_de_estoque_baixo(self):
        self.entrar(self.user_a)
        # entrada de 10, mínimo 5; saída de 6 deixa saldo 4 <= 5
        from ajudapet.models import Movimentacao

        Movimentacao.objects.create(produto=self.produto_a, tipo="saida", quantidade=6, data=self.hoje)
        r = self.client.get(reverse("dashboard"))
        self.assertTrue(any(a["titulo"] == "Estoque baixo" for a in r.context["alertas"]))
