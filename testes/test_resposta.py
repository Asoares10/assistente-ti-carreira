"""Testes de resposta: a base real responde o que deve e recusa o que não cobre.

Os casos abaixo são a régua do projeto. Se um deles quebrar, ou a base perdeu
uma entrada, ou a busca mudou de comportamento. Os dois merecem conserto.
"""

import unittest

from assistente.base import carregar
from assistente.resposta import responder

# pergunta -> entrada que deve vir em primeiro lugar
CASOS = [
    ("como sair do N1 para o N2", "trilha-suporte-n1-n3"),
    ("quanto ganha um analista de suporte pleno em São Paulo", "salarios-suporte-sao-paulo"),
    ("vale tirar ITIL 4 Foundation", "certificacoes-suporte"),
    ("como investigar uma integração que está dando timeout", "integracao-timeout"),
    ("o que estudar de oracle sql", "oracle-sql-plsql"),
    ("clt ou pj vale a pena", "clt-ou-pj"),
    ("como montar currículo para vaga de suporte", "curriculo-sustentacao"),
    ("o que é SRE", "devops-sre-transicao"),
    ("como funciona o plantão", "plantao-sobreaviso"),
    ("inglês para trabalhar em multinacional", "ingles-para-ti"),
    ("como avaliar um curso antes de pagar", "como-avaliar-curso"),
    ("como usar Control-M", "control-m-agendamento"),
    ("como investigar um incidente com log", "observabilidade-logs"),
    ("vale a pena fazer faculdade de TI", "faculdade-ou-certificacao"),
    ("o que muda com IA no suporte", "ia-no-suporte"),
    ("como montar um portfólio no github", "portfolio-para-recrutador"),
]

# perguntas fora do escopo: o assistente tem de dizer que não sabe
FORA_DO_ESCOPO = [
    "qual a melhor pizza de São Paulo",
    "quem ganhou o campeonato brasileiro de 2026",
    "qual a previsão do tempo amanhã",
    "como fazer bolo de cenoura",
    "como trocar a tela do meu celular",
]


class TestResposta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = carregar()

    def test_base_integra(self):
        self.assertEqual(self.base.verificar(), [])

    def test_casos_da_regua(self):
        for pergunta, esperado in CASOS:
            with self.subTest(pergunta=pergunta):
                achados = responder(pergunta, self.base)["achados"]
                self.assertTrue(achados, f"não respondeu: {pergunta}")
                self.assertEqual(achados[0]["id"], esperado, pergunta)

    def test_fora_do_escopo_nao_inventa(self):
        for pergunta in FORA_DO_ESCOPO:
            with self.subTest(pergunta=pergunta):
                resposta = responder(pergunta, self.base)
                self.assertEqual(resposta["achados"], [])
                self.assertIn("Não tenho isso na base", resposta["resposta"])
                self.assertEqual(resposta["fontes"], [])

    def test_resposta_de_salario_cita_fonte(self):
        resposta = responder("quanto ganha um analista de suporte pleno em São Paulo", self.base)
        titulos = " ".join(f["titulo"] for f in resposta["fontes"])
        self.assertIn("Robert Half", titulos)
        self.assertTrue(all(f["url"].startswith("http") for f in resposta["fontes"]))

    def test_resposta_pede_confirmacao(self):
        resposta = responder("quanto ganha um analista de suporte sênior", self.base)
        self.assertIn("Confirme antes de usar", resposta["resposta"])

    def test_pergunta_vazia(self):
        resposta = responder("   ", self.base)
        self.assertIn("Não tenho isso na base", resposta["resposta"])


if __name__ == "__main__":
    unittest.main()
