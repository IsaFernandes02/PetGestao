from django.urls import reverse

from ajudapet.models import Doador, Movimentacao, Produto
from animais.models import Animal
from lar_temporario.models import Acolhimento, LarTemporario
from petcare.models import RegistroSaude
from voluntpet.models import Voluntario

from .base import BaseTestCase


class AnimaisTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.user_a)

    def test_listagem_so_mostra_animais_da_ong(self):
        r = self.client.get(reverse("animais_lista"))
        nomes = [a.nome for a in r.context["pagina"]]
        self.assertEqual(sorted(nomes), ["Mel", "Thor"])

    def test_criar_animal_usa_a_organizacao_do_usuario(self):
        r = self.client.post(reverse("animais_novo"), {"nome": "Rex", "especie": "cao", "sexo": "macho", "situacao": "abrigado"})
        self.assertRedirects(r, reverse("animais_lista"))
        self.assertEqual(Animal.objects.get(nome="Rex").organizacao, self.org_a)

    def test_ong_nao_consegue_forcar_outra_organizacao(self):
        self.client.post(reverse("animais_novo"), {"nome": "Rex", "especie": "cao", "sexo": "macho", "situacao": "abrigado", "organizacao": self.org_b.pk})
        self.assertEqual(Animal.objects.get(nome="Rex").organizacao, self.org_a)

    def test_filtros(self):
        r = self.client.get(reverse("animais_lista"), {"q": "mel"})
        self.assertEqual([a.nome for a in r.context["pagina"]], ["Mel"])
        r = self.client.get(reverse("animais_lista"), {"especie": "gato"})
        self.assertEqual(len(r.context["pagina"]), 0)

    def test_filtro_invalido_e_ignorado(self):
        r = self.client.get(reverse("animais_lista"), {"especie": "dragao"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.context["pagina"]), 2)

    def test_excluir_so_por_post(self):
        self.assertEqual(self.client.get(reverse("animais_excluir", args=[self.animal_a2.pk])).status_code, 405)
        self.assertTrue(Animal.objects.filter(pk=self.animal_a2.pk).exists())
        self.client.post(reverse("animais_excluir", args=[self.animal_a2.pk]))
        self.assertFalse(Animal.objects.filter(pk=self.animal_a2.pk).exists())

    def test_idade_realista(self):
        r = self.client.post(reverse("animais_novo"), {"nome": "Velho", "especie": "cao", "sexo": "macho", "situacao": "abrigado", "idade_meses": 9000})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Animal.objects.filter(nome="Velho").exists())

    def test_nao_pode_marcar_lar_temporario_sem_acolhimento(self):
        r = self.client.post(reverse("animais_editar", args=[self.animal_a.pk]), {"nome": "Mel", "especie": "cao", "sexo": "femea", "situacao": "lar_temporario"})
        self.assertEqual(r.status_code, 200)
        self.animal_a.refresh_from_db()
        self.assertEqual(self.animal_a.situacao, "abrigado")

    def test_data_de_adocao_e_registrada(self):
        self.client.post(reverse("animais_editar", args=[self.animal_a.pk]), {"nome": "Mel", "especie": "cao", "sexo": "femea", "situacao": "adotado"})
        self.animal_a.refresh_from_db()
        self.assertEqual(self.animal_a.adotado_em, self.hoje)

    def test_nome_com_html_e_escapado(self):
        Animal.objects.create(organizacao=self.org_a, nome="<script>alert(1)</script>", especie="cao")
        r = self.client.get(reverse("animais_lista"))
        self.assertNotContains(r, "<script>alert(1)</script>")
        self.assertContains(r, "&lt;script&gt;")

    def test_paginacao(self):
        for i in range(25):
            Animal.objects.create(organizacao=self.org_a, nome=f"P{i:02d}", especie="cao")
        r = self.client.get(reverse("animais_lista"), {"page": 2})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["pagina"].number, 2)
        self.assertEqual(self.client.get(reverse("animais_lista"), {"page": 999}).status_code, 200)


class PetCareTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.user_a)

    def dados(self, **extra):
        base = {"animal": self.animal_a.pk, "tipo": "consulta", "descricao": "Check-up", "data": self.hoje.isoformat(), "status": "pendente"}
        base.update(extra)
        return base

    def test_criar_registro(self):
        r = self.client.post(reverse("petcare_novo"), self.dados())
        self.assertRedirects(r, reverse("petcare_lista"))
        self.assertTrue(RegistroSaude.objects.filter(descricao="Check-up").exists())

    def test_retorno_nao_pode_ser_antes_da_data(self):
        r = self.client.post(reverse("petcare_novo"), self.dados(data_retorno=self.amanha(-3).isoformat()))
        self.assertContains(r, "não pode ser antes")
        self.assertFalse(RegistroSaude.objects.filter(descricao="Check-up").exists())

    def test_nao_registra_para_animal_de_outra_ong(self):
        r = self.client.post(reverse("petcare_novo"), self.dados(animal=self.animal_b.pk))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(RegistroSaude.objects.filter(descricao="Check-up").exists())

    def test_proximos_cuidados_mostra_so_pendentes_futuros(self):
        RegistroSaude.objects.create(animal=self.animal_a, tipo="retorno", descricao="Volta", data=self.hoje, data_retorno=self.amanha(2), status="pendente")
        RegistroSaude.objects.create(animal=self.animal_a, tipo="retorno", descricao="Feita", data=self.hoje, data_retorno=self.amanha(2), status="concluido")
        r = self.client.get(reverse("petcare_lista"))
        self.assertEqual([x.descricao for x in r.context["proximos"]], ["Volta"])


class VoluntPetTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.user_a)

    def dados(self, **extra):
        base = {"nome": "Novo Vol", "email": "n@v.com", "telefone": "(61) 99999-0000", "area": "resgate", "periodo": "manha", "status": "ativo", "disponibilidade": ["qua", "seg"]}
        base.update(extra)
        return base

    def test_criar_voluntario_guarda_dias_em_ordem(self):
        self.client.post(reverse("voluntpet_novo"), self.dados())
        v = Voluntario.objects.get(nome="Novo Vol")
        self.assertEqual(v.disponibilidade, ["seg", "qua"])
        self.assertEqual(v.organizacao, self.org_a)

    def test_exige_disponibilidade(self):
        r = self.client.post(reverse("voluntpet_novo"), self.dados(disponibilidade=[]))
        self.assertContains(r, "pelo menos um dia")

    def test_telefone_invalido(self):
        r = self.client.post(reverse("voluntpet_novo"), self.dados(telefone="123"))
        self.assertContains(r, "telefone com DDD")

    def test_dia_inexistente_e_recusado(self):
        r = self.client.post(reverse("voluntpet_novo"), self.dados(disponibilidade=["xxx"]))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Voluntario.objects.filter(nome="Novo Vol").exists())


class AjudaPetTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.user_a)

    def mov(self, **extra):
        base = {"produto": self.produto_a.pk, "tipo": "saida", "quantidade": 3, "data": self.hoje.isoformat()}
        base.update(extra)
        return base

    def test_saldo_calculado_na_listagem(self):
        r = self.client.get(reverse("ajudapet_produtos_lista"))
        self.assertEqual(r.context["pagina"][0].saldo_calc, 10)

    def test_saida_dentro_do_saldo(self):
        self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov())
        self.assertEqual(self.produto_a.saldo(), 7)

    def test_saida_maior_que_o_saldo_e_recusada(self):
        r = self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(quantidade=11))
        self.assertContains(r, "Saldo insuficiente")
        self.assertEqual(self.produto_a.saldo(), 10)

    def test_quantidade_zero_ou_negativa(self):
        for q in (0, -2):
            r = self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(quantidade=q))
            self.assertEqual(r.status_code, 200)
        self.assertEqual(Movimentacao.objects.filter(produto=self.produto_a).count(), 1)

    def test_doador_so_em_entrada(self):
        r = self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(doador=self.doador_a.pk))
        self.assertContains(r, "só pode ser informado em entradas")

    def test_doador_de_outra_ong_nao_aparece_nem_vale(self):
        r = self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(tipo="entrada", doador=self.doador_b.pk))
        self.assertEqual(r.status_code, 200)

    def test_produto_de_outra_ong_nao_vale(self):
        r = self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(produto=self.produto_b.pk, tipo="entrada"))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Movimentacao.objects.filter(produto=self.produto_b).exists())

    def test_editar_saida_respeita_saldo_sem_contar_ela_mesma(self):
        self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(quantidade=8))
        saida = Movimentacao.objects.get(tipo="saida")
        r = self.client.post(reverse("ajudapet_movimentacoes_editar", args=[saida.pk]), self.mov(quantidade=10))
        self.assertRedirects(r, reverse("ajudapet_movimentacoes_lista"))
        r = self.client.post(reverse("ajudapet_movimentacoes_editar", args=[saida.pk]), self.mov(quantidade=11))
        self.assertContains(r, "Saldo insuficiente")

    def test_nao_exclui_entrada_que_deixaria_saldo_negativo(self):
        self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(quantidade=8))
        r = self.client.post(reverse("ajudapet_movimentacoes_excluir", args=[self.entrada_a.pk]), follow=True)
        self.assertContains(r, "estoque ficaria negativo")
        self.assertTrue(Movimentacao.objects.filter(pk=self.entrada_a.pk).exists())

    def test_nao_exclui_produto_com_movimentacoes(self):
        r = self.client.post(reverse("ajudapet_produtos_excluir", args=[self.produto_a.pk]), follow=True)
        self.assertContains(r, "não pode ser excluído")
        self.assertTrue(Produto.objects.filter(pk=self.produto_a.pk).exists())

    def test_exclui_produto_sem_movimentacoes(self):
        p = Produto.objects.create(organizacao=self.org_a, nome="Vazio")
        self.client.post(reverse("ajudapet_produtos_excluir", args=[p.pk]))
        self.assertFalse(Produto.objects.filter(pk=p.pk).exists())

    def test_estoque_baixo_e_destacado(self):
        self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(quantidade=6))
        r = self.client.get(reverse("ajudapet_produtos_lista"))
        self.assertTrue(r.context["alerta_estoque"])
        self.assertContains(r, "Estoque baixo")

    def test_filtro_estoque_baixo(self):
        self.client.post(reverse("ajudapet_movimentacoes_novo"), self.mov(quantidade=6))
        r = self.client.get(reverse("ajudapet_produtos_lista"), {"situacao": "baixo"})
        self.assertEqual(len(r.context["pagina"]), 1)
        r = self.client.get(reverse("ajudapet_produtos_lista"), {"situacao": "normal"})
        self.assertEqual(len(r.context["pagina"]), 0)

    def test_doadores_crud(self):
        self.client.post(reverse("ajudapet_doadores_novo"), {"nome": "Novo Doador", "telefone": "", "email": ""})
        self.assertTrue(Doador.objects.filter(nome="Novo Doador", organizacao=self.org_a).exists())

    def test_ajudapet_raiz_redireciona_para_estoque(self):
        self.assertRedirects(self.client.get("/ajudapet/"), reverse("ajudapet_produtos_lista"), fetch_redirect_response=False)


class LarTemporarioTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.user_a)

    def dados_acolhimento(self, **extra):
        base = {"animal": self.animal_a.pk, "lar": self.lar_a.pk, "data_entrada": self.hoje.isoformat(), "status": "ativo"}
        base.update(extra)
        return base

    def test_acolhimento_atualiza_situacao_do_animal(self):
        r = self.client.post(reverse("acolhimentos_novo"), self.dados_acolhimento())
        self.assertRedirects(r, reverse("acolhimentos_lista"))
        self.animal_a.refresh_from_db()
        self.assertEqual(self.animal_a.situacao, "lar_temporario")

    def test_finalizar_devolve_animal_ao_abrigo(self):
        ac = self.acolher()
        self.client.post(reverse("acolhimentos_editar", args=[ac.pk]), self.dados_acolhimento(status="finalizado"))
        self.animal_a.refresh_from_db()
        self.assertEqual(self.animal_a.situacao, "abrigado")

    def test_excluir_acolhimento_ativo_devolve_animal(self):
        ac = self.acolher()
        self.client.post(reverse("acolhimentos_excluir", args=[ac.pk]))
        self.animal_a.refresh_from_db()
        self.assertEqual(self.animal_a.situacao, "abrigado")

    def test_lar_sem_vaga(self):
        self.acolher(self.animal_a2)
        r = self.client.post(reverse("acolhimentos_novo"), self.dados_acolhimento())
        self.assertContains(r, "não tem vagas")
        self.assertFalse(Acolhimento.objects.filter(animal=self.animal_a).exists())

    def test_lar_inativo_nao_recebe(self):
        self.lar_a.status = "inativo"
        self.lar_a.save()
        r = self.client.post(reverse("acolhimentos_novo"), self.dados_acolhimento())
        self.assertContains(r, "inativo")

    def test_animal_so_pode_ter_um_acolhimento_ativo(self):
        self.acolher()
        outro = LarTemporario.objects.create(organizacao=self.org_a, responsavel="Outro", telefone="(61) 99999-5555", capacidade=3)
        r = self.client.post(reverse("acolhimentos_novo"), self.dados_acolhimento(lar=outro.pk))
        self.assertContains(r, "já possui um acolhimento ativo")

    def test_animal_adotado_nao_e_acolhido(self):
        self.animal_a.situacao = "adotado"
        self.animal_a.save()
        r = self.client.post(reverse("acolhimentos_novo"), self.dados_acolhimento())
        self.assertContains(r, "já foi adotado")

    def test_previsao_antes_da_entrada(self):
        r = self.client.post(reverse("acolhimentos_novo"), self.dados_acolhimento(previsao_saida=self.amanha(-2).isoformat()))
        self.assertContains(r, "não pode ser antes")

    def test_animal_de_outra_ong_nao_vale(self):
        r = self.client.post(reverse("acolhimentos_novo"), self.dados_acolhimento(animal=self.animal_b.pk))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Acolhimento.objects.filter(animal=self.animal_b).exists())

    def test_lar_de_outra_ong_nao_vale(self):
        r = self.client.post(reverse("acolhimentos_novo"), self.dados_acolhimento(lar=self.lar_b.pk))
        self.assertEqual(r.status_code, 200)

    def test_editar_acolhimento_no_mesmo_lar_cheio_funciona(self):
        ac = self.acolher()
        r = self.client.post(reverse("acolhimentos_editar", args=[ac.pk]), self.dados_acolhimento(observacoes="ok"))
        self.assertRedirects(r, reverse("acolhimentos_lista"))

    def test_trocar_animal_sincroniza_o_antigo(self):
        ac = self.acolher()
        self.client.post(reverse("acolhimentos_editar", args=[ac.pk]), self.dados_acolhimento(animal=self.animal_a2.pk))
        self.animal_a.refresh_from_db()
        self.animal_a2.refresh_from_db()
        self.assertEqual(self.animal_a.situacao, "abrigado")
        self.assertEqual(self.animal_a2.situacao, "lar_temporario")

    def test_nao_exclui_lar_com_acolhimento_ativo(self):
        self.acolher()
        r = self.client.post(reverse("lares_excluir", args=[self.lar_a.pk]), follow=True)
        self.assertContains(r, "possui animais acolhidos")
        self.assertTrue(LarTemporario.objects.filter(pk=self.lar_a.pk).exists())

    def test_nao_exclui_animal_acolhido(self):
        self.acolher()
        r = self.client.post(reverse("animais_excluir", args=[self.animal_a.pk]), follow=True)
        self.assertContains(r, "está em um lar temporário")
        self.assertTrue(Animal.objects.filter(pk=self.animal_a.pk).exists())

    def test_nao_inativa_lar_com_animais(self):
        self.acolher()
        dados = {"responsavel": "Lar A", "telefone": "(61) 99999-3333", "capacidade": 1, "tipo_animais": "ambos", "status": "inativo"}
        r = self.client.post(reverse("lares_editar", args=[self.lar_a.pk]), dados)
        self.assertContains(r, "Finalize os acolhimentos")

    def test_capacidade_nao_pode_ficar_abaixo_da_ocupacao(self):
        outro = LarTemporario.objects.create(organizacao=self.org_a, responsavel="Cheio", telefone="(61) 99999-5555", capacidade=2)
        self.acolher(self.animal_a, outro)
        self.acolher(self.animal_a2, outro)
        dados = {"responsavel": "Cheio", "telefone": "(61) 99999-5555", "capacidade": 1, "tipo_animais": "ambos", "status": "disponivel"}
        r = self.client.post(reverse("lares_editar", args=[outro.pk]), dados)
        self.assertContains(r, "já acolhe 2")

    def test_situacao_do_lar(self):
        self.assertEqual(LarTemporario.objects.get(pk=self.lar_a.pk).situacao_exibida[0], "disponivel")
        self.acolher()
        from core.escopo import lares_permitidos

        lar = lares_permitidos(self.user_a).get(pk=self.lar_a.pk)
        self.assertEqual(lar.vagas, 0)
        self.assertEqual(lar.situacao_exibida[0], "ocupado")

    def test_filtro_de_situacao_do_lar(self):
        self.acolher()
        r = self.client.get(reverse("lares_lista"), {"situacao": "ocupado"})
        self.assertEqual([lar.pk for lar in r.context["pagina"]], [self.lar_a.pk])
        r = self.client.get(reverse("lares_lista"), {"situacao": "disponivel"})
        self.assertEqual(len(r.context["pagina"]), 0)

    def test_cadastro_de_lar_com_endereco_viacep(self):
        dados = {"responsavel": "Nova Lar", "telefone": "(61) 99999-0000", "capacidade": 2, "tipo_animais": "gatos", "status": "disponivel",
                 "cep": "70040010", "rua": "Rua A", "bairro": "Centro", "cidade": "Brasília", "estado": "df"}
        self.client.post(reverse("lares_novo"), dados)
        lar = LarTemporario.objects.get(responsavel="Nova Lar")
        self.assertEqual((lar.cep, lar.estado, lar.organizacao), ("70040-010", "DF", self.org_a))

    def test_capacidade_zero(self):
        dados = {"responsavel": "Z", "telefone": "(61) 99999-0000", "capacidade": 0, "tipo_animais": "gatos", "status": "disponivel"}
        r = self.client.post(reverse("lares_novo"), dados)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(LarTemporario.objects.filter(responsavel="Z").exists())


class AdminDaPlataformaTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def test_admin_ve_animais_de_todas_as_ongs(self):
        r = self.client.get(reverse("animais_lista"))
        self.assertEqual(len(r.context["pagina"]), 3)

    def test_admin_precisa_escolher_a_organizacao(self):
        r = self.client.post(reverse("animais_novo"), {"nome": "X", "especie": "cao", "sexo": "macho", "situacao": "abrigado"})
        self.assertEqual(r.status_code, 200)
        r = self.client.post(reverse("animais_novo"), {"nome": "X", "especie": "cao", "sexo": "macho", "situacao": "abrigado", "organizacao": self.org_b.pk})
        self.assertRedirects(r, reverse("animais_lista"))
        self.assertEqual(Animal.objects.get(nome="X").organizacao, self.org_b)

    def test_admin_nao_mistura_organizacoes_no_acolhimento(self):
        r = self.client.post(reverse("acolhimentos_novo"), {"animal": self.animal_a.pk, "lar": self.lar_b.pk, "data_entrada": self.hoje.isoformat(), "status": "ativo"})
        self.assertContains(r, "mesma organização")

    def test_admin_gerencia_organizacoes(self):
        r = self.client.post(reverse("organizacoes_novo"), {"nome": "Criada pelo admin", "tipo": "ong"})
        self.assertRedirects(r, reverse("organizacoes_lista"))
        self.assertEqual(self.client.get(reverse("organizacoes_lista")).status_code, 200)

    def test_nao_exclui_organizacao_com_dados(self):
        r = self.client.post(reverse("organizacoes_excluir", args=[self.org_a.pk]), follow=True)
        self.assertContains(r, "não pode ser excluída")


class RelatoriosTests(BaseTestCase):
    def test_relatorio_e_csv_da_ong(self):
        self.entrar(self.user_a)
        r = self.client.get(reverse("relatorio_saude"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["resumo"]["total_animais"], 2)
        r = self.client.get(reverse("relatorio_saude_csv"), {"tabela": "animais"})
        corpo = r.content.decode()
        self.assertIn("Mel", corpo)
        self.assertNotIn("Fantasma", corpo)

    def test_csv_protege_contra_injecao_de_formula(self):
        Animal.objects.create(organizacao=self.org_a, nome="=HYPERLINK(\"http://x\")", especie="cao")
        self.entrar(self.user_a)
        corpo = self.client.get(reverse("relatorio_saude_csv"), {"tabela": "animais"}).content.decode()
        self.assertIn("'=HYPERLINK", corpo)
        self.assertNotIn(";=HYPERLINK", corpo)
        self.assertFalse(any(linha.startswith("=") for linha in corpo.splitlines()))

    def test_filtros_do_relatorio(self):
        self.entrar(self.user_a)
        r = self.client.get(reverse("relatorio_saude"), {"especie": "gato", "inicio": "lixo"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["resumo"]["total_animais"], 0)
