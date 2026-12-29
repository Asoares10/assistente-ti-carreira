"""Testes da busca: tokenização, índice e cobertura."""

import unittest

from assistente.busca import Indice, normalizar, tokenizar

ENTRADAS = [
    {
        "id": "linux",
        "titulo": "Linux para sustentação",
        "tema": ["linux", "shell"],
        "resumo": "Comandos que aparecem em incidente.",
        "texto": "ps, top, df, tail, grep, journalctl",
    },
    {
        "id": "oracle",
        "titulo": "Oracle SQL",
        "tema": ["oracle", "sql", "banco"],
        "resumo": "Consulta de diagnóstico no banco.",
        "texto": "select, join, índice, plano de execução",
    },
]


class TestTokenizacao(unittest.TestCase):
    def test_remove_acento(self):
        self.assertEqual(normalizar("Certificação"), "certificacao")
        self.assertEqual(tokenizar("certificação"), tokenizar("certificacao"))

    def test_corta_plural(self):
        self.assertEqual(tokenizar("certificações"), ["certificacao"])
        self.assertEqual(tokenizar("jobs"), ["job"])

    def test_ignora_stopword(self):
        self.assertNotIn("como", tokenizar("como funciona o plantão"))
        self.assertNotIn("para", tokenizar("curso para suporte"))

    def test_mantem_termo_tecnico(self):
        self.assertIn("control-m", tokenizar("job no Control-M"))
        self.assertIn("pl/sql", tokenizar("PL/SQL e SQL"))

    def test_pergunta_vazia(self):
        self.assertEqual(tokenizar("   ?! "), [])


class TestIndice(unittest.TestCase):
    def setUp(self):
        self.indice = Indice(ENTRADAS)

    def test_titulo_pesa_mais(self):
        resultado = self.indice.buscar("linux", limite=2)
        self.assertEqual(resultado[0]["entrada"]["id"], "linux")

    def test_cobertura_conta_termos(self):
        resultado = self.indice.buscar("oracle sql índice", limite=1)[0]
        self.assertEqual(resultado["cobertura"], 1.0)

    def test_sem_termo_nao_retorna(self):
        self.assertEqual(self.indice.buscar("pizza de calabresa"), [])

    def test_termo_fora_aparece(self):
        resultado = self.indice.buscar("linux kubernetes", limite=1)[0]
        self.assertEqual(resultado["termos_fora"], ["kubernetes"])

    def test_limite_respeitado(self):
        self.assertLessEqual(len(self.indice.buscar("linux oracle", limite=1)), 1)


if __name__ == "__main__":
    unittest.main()
