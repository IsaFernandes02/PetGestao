"""
Isolamento entre ONGs: nenhuma ONG pode ver, editar ou excluir dados de outra,
nem pela interface, nem pela URL, nem pela API.
"""

from django.urls import reverse

from ajudapet.models import Doador, Movimentacao, Produto
from animais.models import Animal
from lar_temporario.models import LarTemporario
from petcare.models import RegistroSaude
from voluntpet.models import Voluntario

from .base import BaseTestCase


class IsolamentoSiteTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.user_a)
        self.acolhimento_b = self.acolher(self.animal_b, self.lar_b)
        self.mov_b = Movimentacao.objects.create(produto=self.produto_b, tipo="entrada", quantidade=5, data=self.hoje)

    # (nome da rota base, objeto da ONG B)
    def casos(self):
        return [
            ("animais", self.animal_b),
            ("petcare", self.registro_b),
            ("voluntpet", self.vol_b),
            ("lares", self.lar_b),
            ("acolhimentos", self.acolhimento_b),
            ("ajudapet_produtos", self.produto_b),
            ("ajudapet_doadores", self.doador_b),
            ("ajudapet_movimentacoes", self.mov_b),
        ]

    def test_editar_objeto_de_outra_ong_da_404(self):
        for prefixo, obj in self.casos():
            url = reverse(f"{prefixo}_editar", args=[obj.pk])
            self.assertEqual(self.client.get(url).status_code, 404, prefixo)
            self.assertEqual(self.client.post(url, {}).status_code, 404, prefixo)

    def test_excluir_objeto_de_outra_ong_da_404_e_nao_apaga(self):
        for prefixo, obj in self.casos():
            r = self.client.post(reverse(f"{prefixo}_excluir", args=[obj.pk]))
            self.assertEqual(r.status_code, 404, prefixo)
            self.assertTrue(type(obj).objects.filter(pk=obj.pk).exists(), prefixo)

    def test_listagens_nao_vazam_dados(self):
        nomes_proibidos = ["Fantasma", "Rotina B", "Ração B", "Vol B", "Lar B", "Doador B"]
        for prefixo in ["animais", "petcare", "voluntpet", "lares", "acolhimentos", "ajudapet_produtos", "ajudapet_doadores", "ajudapet_movimentacoes"]:
            r = self.client.get(reverse(f"{prefixo}_lista"))
            for nome in nomes_proibidos:
                self.assertNotContains(r, nome, msg_prefix=prefixo)

    def test_busca_nao_encontra_dados_de_outra_ong(self):
        r = self.client.get(reverse("animais_lista"), {"q": "Fantasma"})
        self.assertEqual(len(r.context["pagina"]), 0)

    def test_relatorios_e_dashboard_nao_vazam(self):
        self.assertNotContains(self.client.get(reverse("relatorio_saude")), "Fantasma")
        self.assertNotContains(self.client.get(reverse("relatorio_saude")), "Rotina B")
        self.assertEqual(self.client.get(reverse("dashboard")).context["resumo"]["animais"], 2)

    def test_ong_nao_acessa_area_de_organizacoes(self):
        for nome in ["organizacoes_lista", "organizacoes_novo"]:
            self.assertEqual(self.client.get(reverse(nome)).status_code, 403)
        self.assertEqual(self.client.post(reverse("organizacoes_excluir", args=[self.org_b.pk])).status_code, 403)

    def test_usuario_sem_organizacao_nao_ve_nada(self):
        from django.contrib.auth import get_user_model

        from contas.models import Perfil

        u = get_user_model().objects.create_user("sem@x.com", "sem@x.com", "Senha@Forte123")
        Perfil.objects.create(usuario=u, tipo="ong")
        self.client.logout()
        self.client.login(username="sem@x.com", password="Senha@Forte123")
        self.assertEqual(len(self.client.get(reverse("animais_lista")).context["pagina"]), 0)
        r = self.client.post(reverse("animais_novo"), {"nome": "X", "especie": "cao", "sexo": "macho", "situacao": "abrigado"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Animal.objects.filter(nome="X").exists())

    def test_usuario_sem_perfil_nao_ve_nada(self):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_user("semperfil@x.com", "semperfil@x.com", "Senha@Forte123")
        self.client.logout()
        self.client.login(username="semperfil@x.com", password="Senha@Forte123")
        self.assertEqual(len(self.client.get(reverse("animais_lista")).context["pagina"]), 0)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)


class IsolamentoApiTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.user_a)

    def test_lista_so_da_propria_ong(self):
        nomes = [a["nome"] for a in self.client.get("/api/animais/").json()["results"]]
        self.assertEqual(sorted(nomes), ["Mel", "Thor"])

    def test_detalhe_de_outra_ong_da_404(self):
        for rota, obj in [("animais", self.animal_b), ("registros-saude", self.registro_b), ("voluntarios", self.vol_b), ("lares-temporarios", self.lar_b)]:
            self.assertEqual(self.client.get(f"/api/{rota}/{obj.pk}/").status_code, 404, rota)
            self.assertEqual(self.client.delete(f"/api/{rota}/{obj.pk}/").status_code, 404, rota)

    def test_criar_animal_ignora_organizacao_enviada(self):
        r = self.client.post("/api/animais/", {"nome": "Via API", "especie": "cao", "organizacao": self.org_b.pk}, content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Animal.objects.get(nome="Via API").organizacao, self.org_a)

    def test_registro_para_animal_de_outra_ong_e_recusado(self):
        r = self.client.post("/api/registros-saude/", {"animal": self.animal_b.pk, "tipo": "vacina", "descricao": "x", "data": "2026-01-01"}, content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_acolhimento_com_lar_de_outra_ong_e_recusado(self):
        r = self.client.post("/api/acolhimentos/", {"animal": self.animal_a.pk, "lar": self.lar_b.pk, "data_entrada": "2026-01-01", "status": "ativo"}, content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_editar_acolhimento_nao_burla_a_regra_de_ong(self):
        ac = self.acolher()
        r = self.client.patch(f"/api/acolhimentos/{ac.pk}/", {"lar": self.lar_b.pk}, content_type="application/json")
        self.assertEqual(r.status_code, 400)
        ac.refresh_from_db()
        self.assertEqual(ac.lar, self.lar_a)

    def test_acolhimento_respeita_vagas(self):
        self.acolher(self.animal_a2)
        r = self.client.post("/api/acolhimentos/", {"animal": self.animal_a.pk, "lar": self.lar_a.pk, "data_entrada": "2026-01-01", "status": "ativo"}, content_type="application/json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("lar", r.json())

    def test_api_nao_exclui_lar_ocupado(self):
        self.acolher()
        r = self.client.delete(f"/api/lares-temporarios/{self.lar_a.pk}/")
        self.assertEqual(r.status_code, 400)
        self.assertTrue(LarTemporario.objects.filter(pk=self.lar_a.pk).exists())

    def test_api_nao_marca_lar_temporario_na_mao(self):
        r = self.client.patch(f"/api/animais/{self.animal_a.pk}/", {"situacao": "lar_temporario"}, content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_ong_nao_escreve_em_organizacoes(self):
        r = self.client.post("/api/organizacoes/", {"nome": "X"}, content_type="application/json")
        self.assertEqual(r.status_code, 403)
        r = self.client.patch(f"/api/organizacoes/{self.org_a.pk}/", {"nome": "Y"}, content_type="application/json")
        self.assertEqual(r.status_code, 403)

    def test_ong_so_enxerga_a_propria_organizacao(self):
        ids = [o["id"] for o in self.client.get("/api/organizacoes/").json()["results"]]
        self.assertEqual(ids, [self.org_a.pk])

    def test_anonimo_nao_acessa_api(self):
        self.client.logout()
        for rota in ["animais", "registros-saude", "voluntarios", "lares-temporarios", "acolhimentos", "organizacoes", "eu"]:
            self.assertIn(self.client.get(f"/api/{rota}/").status_code, (401, 403), rota)

    def test_voluntario_via_api(self):
        r = self.client.post("/api/voluntarios/", {"nome": "V", "email": "v@v.com", "telefone": "(61) 99999-0000", "area": "resgate", "periodo": "manha", "disponibilidade": ["seg"]}, content_type="application/json")
        self.assertEqual(r.status_code, 201)
        r = self.client.post("/api/voluntarios/", {"nome": "V", "email": "v@v.com", "telefone": "1", "area": "resgate", "periodo": "manha", "disponibilidade": []}, content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_admin_via_api_ve_tudo(self):
        self.entrar(self.admin)
        self.assertEqual(self.client.get("/api/animais/").json()["count"], 3)


class CepTests(BaseTestCase):
    def test_cep_publico_valido(self):
        from unittest import mock

        with mock.patch("organizacoes.views.consultar_cep", return_value={"cep": "70040010", "rua": "R", "bairro": "B", "cidade": "C", "estado": "DF"}):
            r = self.client.get("/cep/", {"cep": "70040-010"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["cidade"], "C")

    def test_cep_invalido_nao_chama_a_internet(self):
        r = self.client.get("/cep/", {"cep": "123"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("erro", r.json())

    def test_cep_falha_do_servico_vira_mensagem(self):
        from unittest import mock

        import requests

        with mock.patch("organizacoes.servicos.requests.get", side_effect=requests.Timeout):
            r = self.client.get("/cep/", {"cep": "70040010"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("demorou", r.json()["erro"])

    def test_cep_nao_encontrado(self):
        from unittest import mock

        resposta = mock.Mock()
        resposta.json.return_value = {"erro": True}
        resposta.raise_for_status.return_value = None
        with mock.patch("organizacoes.servicos.requests.get", return_value=resposta):
            r = self.client.get("/cep/", {"cep": "99999999"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("não encontrado", r.json()["erro"])

    def test_limite_por_ip(self):
        from django.core.cache import cache
        from django.test import override_settings

        cache.clear()
        with override_settings(CEP_LIMITE_POR_MINUTO=3):
            codigos = [self.client.get("/cep/", {"cep": "1"}).status_code for _ in range(5)]
        self.assertEqual(codigos, [400, 400, 400, 429, 429])
        cache.clear()

    def test_so_aceita_get(self):
        self.assertEqual(self.client.post("/cep/", {"cep": "70040010"}).status_code, 405)
