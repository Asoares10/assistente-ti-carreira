"""Testes do servidor: sobe numa porta livre, conversa por HTTP e derruba."""

import json
import os
import threading
import unittest
import urllib.error
import urllib.request

from assistente.base import carregar
from assistente.servidor import criar_servidor


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.pop("LLM_API_KEY", None)  # garante o modo local
        cls.servidor = criar_servidor("127.0.0.1", 0, carregar())
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def url(self, caminho: str) -> str:
        return f"http://127.0.0.1:{self.porta}{caminho}"

    def pedir(self, caminho: str) -> tuple[int, bytes]:
        try:
            with urllib.request.urlopen(self.url(caminho), timeout=10) as resposta:
                return resposta.status, resposta.read()
        except urllib.error.HTTPError as erro:
            return erro.code, erro.read()

    def conversar(self, corpo: dict) -> tuple[int, dict]:
        requisicao = urllib.request.Request(
            self.url("/api/chat"),
            data=json.dumps(corpo).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=20) as resposta:
                return resposta.status, json.loads(resposta.read().decode("utf-8"))
        except urllib.error.HTTPError as erro:
            return erro.code, json.loads(erro.read().decode("utf-8"))

    def test_pagina_principal(self):
        codigo, corpo = self.pedir("/")
        self.assertEqual(codigo, 200)
        self.assertIn(b"Assistente de TI e carreira", corpo)

    def test_arquivos_da_interface(self):
        for caminho in ("/estilo.css", "/app.js", "/favicon.svg"):
            with self.subTest(caminho=caminho):
                codigo, corpo = self.pedir(caminho)
                self.assertEqual(codigo, 200)
                self.assertTrue(corpo)

    def test_saude(self):
        codigo, corpo = self.pedir("/api/saude")
        self.assertEqual(codigo, 200)
        dados = json.loads(corpo.decode("utf-8"))
        self.assertTrue(dados["ok"])
        self.assertEqual(dados["modo"], "local")
        self.assertGreater(dados["entradas"], 10)

    def test_chat_responde(self):
        codigo, dados = self.conversar({"pergunta": "vale tirar ITIL 4 Foundation"})
        self.assertEqual(codigo, 200)
        self.assertEqual(dados["modo"], "local")
        self.assertIn("ITIL", dados["resposta"])
        self.assertTrue(dados["fontes"])

    def test_chat_recusa_fora_do_escopo(self):
        codigo, dados = self.conversar({"pergunta": "qual a melhor pizza de São Paulo"})
        self.assertEqual(codigo, 200)
        self.assertIn("Não tenho isso na base", dados["resposta"])

    def test_chat_sem_pergunta(self):
        codigo, dados = self.conversar({"pergunta": ""})
        self.assertEqual(codigo, 400)
        self.assertIn("pergunta", dados["erro"])

    def test_rota_inexistente(self):
        codigo, _ = self.pedir("/nao-existe")
        self.assertEqual(codigo, 404)


if __name__ == "__main__":
    unittest.main()
