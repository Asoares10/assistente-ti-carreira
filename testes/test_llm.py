"""Testes do modo IA: cliente do provedor e queda para o modo local.

Nenhuma chave real é usada. Um servidor de mentira responde no lugar do
provedor, para testar sucesso, erro e o caminho de fallback do servidor.
"""

import json
import os
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from assistente import llm
from assistente.prompt import PROMPT_SISTEMA, montar_contexto


class ProvedorFalso(BaseHTTPRequestHandler):
    """Imita um endpoint de chat completions da OpenAI."""

    resposta_texto = "Resposta do provedor de teste."
    codigo = 200

    def do_POST(self):  # noqa: N802
        tamanho = int(self.headers.get("Content-Length", 0))
        self.rfile.read(tamanho)
        if self.codigo != 200:
            corpo = json.dumps({"error": "falha simulada"}).encode()
            self.send_response(self.codigo)
        else:
            corpo = json.dumps(
                {"choices": [{"message": {"content": self.resposta_texto}}]}
            ).encode()
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *args):
        pass


class TestModoIA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.provedor = ThreadingHTTPServer(("127.0.0.1", 0), ProvedorFalso)
        cls.url = f"http://127.0.0.1:{cls.provedor.server_address[1]}/v1/chat/completions"
        threading.Thread(target=cls.provedor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.provedor.shutdown()
        cls.provedor.server_close()

    def setUp(self):
        self.ambiente = dict(os.environ)
        os.environ.pop("LLM_API_KEY", None)
        os.environ["LLM_URL"] = self.url
        ProvedorFalso.codigo = 200

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.ambiente)

    def test_sem_chave_nao_esta_disponivel(self):
        self.assertFalse(llm.disponivel())

    def test_pergunta_sem_chave_falha(self):
        with self.assertRaises(llm.ErroLLM):
            llm.perguntar("qualquer coisa", "instruções")

    def test_pergunta_com_chave(self):
        os.environ["LLM_API_KEY"] = "chave-de-teste"
        self.assertTrue(llm.disponivel())
        texto = llm.perguntar("vale ITIL?", "instruções", [{"papel": "usuario", "texto": "oi"}])
        self.assertEqual(texto, ProvedorFalso.resposta_texto)

    def test_erro_do_provedor_vira_excecao(self):
        os.environ["LLM_API_KEY"] = "chave-de-teste"
        ProvedorFalso.codigo = 500
        with self.assertRaises(llm.ErroLLM) as contexto:
            llm.perguntar("vale ITIL?", "instruções")
        self.assertIn("500", str(contexto.exception))

    def test_prompt_tem_as_regras(self):
        self.assertIn("não pode inventar", PROMPT_SISTEMA)
        self.assertIn("português do Brasil", PROMPT_SISTEMA)
        self.assertIn("{contexto}", PROMPT_SISTEMA)

    def test_contexto_traz_fonte(self):
        achados = [
            {
                "entrada": {
                    "id": "x",
                    "titulo": "Título",
                    "resumo": "Resumo",
                    "texto": "Texto",
                    "atualizado_em": "2026-12",
                    "fontes": [{"titulo": "Fonte", "url": "https://exemplo.test"}],
                }
            }
        ]
        contexto = montar_contexto(achados)
        self.assertIn("https://exemplo.test", contexto)
        self.assertIn("Título", contexto)


class TestFallbackNoServidor(unittest.TestCase):
    """Com provedor fora do ar, o servidor responde pela base e avisa."""

    @classmethod
    def setUpClass(cls):
        from assistente.base import carregar
        from assistente.servidor import criar_servidor

        cls.servidor = criar_servidor("127.0.0.1", 0, carregar())
        cls.porta = cls.servidor.server_address[1]
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def setUp(self):
        self.ambiente = dict(os.environ)
        os.environ["LLM_API_KEY"] = "chave-de-teste"
        os.environ["LLM_URL"] = "http://127.0.0.1:9/v1/chat/completions"  # porta fechada

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.ambiente)

    def test_cai_para_base_local(self):
        requisicao = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/chat",
            data=json.dumps({"pergunta": "vale tirar ITIL 4 Foundation"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(requisicao, timeout=30) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
        self.assertEqual(dados["modo"], "local")
        self.assertIn("aviso", dados)
        self.assertIn("ITIL", dados["resposta"])


if __name__ == "__main__":
    unittest.main()
