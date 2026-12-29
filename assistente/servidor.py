"""Servidor HTTP do assistente: interface, API e arquivos estáticos.

Só a biblioteca padrão: `http.server` serve a página e responde a API.
A interface é HTML, CSS e JavaScript puros, sem CDN, para rodar offline.
"""

from __future__ import annotations

import json
import pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import llm
from .base import Base
from .prompt import PROMPT_SISTEMA, montar_contexto
from .resposta import responder as responder_local

PASTA_WEB = pathlib.Path(__file__).resolve().parent / "web"
ARQUIVOS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/estilo.css": ("estilo.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
}
LIMITE_CORPO = 64 * 1024
MAX_HISTORICO = 8


class Manipulador(BaseHTTPRequestHandler):
    server_version = "AssistenteTI/1.0"
    base: Base  # injetado por criar_servidor

    # ---------- utilidades ----------

    def _responder(self, codigo: int, corpo: bytes, tipo: str) -> None:
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def _json(self, codigo: int, dados: dict) -> None:
        self._responder(codigo, json.dumps(dados, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _erro(self, codigo: int, mensagem: str) -> None:
        self._json(codigo, {"erro": mensagem})

    # ---------- rotas ----------

    def do_GET(self) -> None:  # noqa: N802 (nome exigido pela biblioteca)
        caminho = self.path.split("?", 1)[0]
        if caminho == "/api/saude":
            cfg = llm.configuracao()
            self._json(
                200,
                {
                    "ok": True,
                    "modo": "ia" if cfg["chave"] else "local",
                    "modelo": cfg["modelo"] if cfg["chave"] else None,
                    "entradas": len(self.base),
                },
            )
            return
        if caminho == "/api/assuntos":
            self._json(200, {"assuntos": self.base.assuntos()})
            return
        if caminho in ARQUIVOS:
            nome, tipo = ARQUIVOS[caminho]
            arquivo = PASTA_WEB / nome
            if not arquivo.is_file():
                self._erro(500, f"arquivo da interface ausente: {nome}")
                return
            self._responder(200, arquivo.read_bytes(), tipo)
            return
        self._erro(404, "rota não encontrada")

    def do_POST(self) -> None:  # noqa: N802
        if self.path.split("?", 1)[0] != "/api/chat":
            self._erro(404, "rota não encontrada")
            return

        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            self._erro(400, "cabeçalho Content-Length inválido")
            return
        if tamanho <= 0:
            self._erro(400, "corpo vazio")
            return
        if tamanho > LIMITE_CORPO:
            self._erro(413, "pergunta grande demais")
            return

        try:
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._erro(400, "o corpo precisa ser JSON")
            return
        if not isinstance(dados, dict):
            self._erro(400, "o corpo precisa ser um objeto JSON")
            return

        pergunta = str(dados.get("pergunta", "")).strip()
        if not pergunta:
            self._erro(400, "mande o campo 'pergunta'")
            return
        if len(pergunta) > 2000:
            self._erro(413, "pergunta grande demais (máximo 2000 caracteres)")
            return

        historico = dados.get("historico")
        if not isinstance(historico, list):
            historico = []
        historico = [t for t in historico if isinstance(t, dict)][-MAX_HISTORICO:]

        achados = self.base.buscar(pergunta, limite=3)
        local = responder_local(pergunta, self.base)

        resposta = {
            "pergunta": pergunta,
            "modo": "local",
            "resposta": local["resposta"],
            "fontes": local["fontes"],
            "relacionados": local["relacionados"],
            "cobertura": local["cobertura"],
        }

        if llm.disponivel():
            instrucoes = PROMPT_SISTEMA.format(contexto=montar_contexto(achados))
            try:
                resposta["resposta"] = llm.perguntar(pergunta, instrucoes, historico)
                resposta["modo"] = "ia"
            except llm.ErroLLM as erro:
                resposta["aviso"] = f"IA indisponível ({erro}). Respondi pela base local."

        self._json(200, resposta)

    def log_message(self, formato: str, *args) -> None:
        if getattr(self.server, "verboso", False):
            super().log_message(formato, *args)


def criar_servidor(host: str = "127.0.0.1", porta: int = 8000, base: Base | None = None, verboso: bool = False) -> ThreadingHTTPServer:
    if base is None:
        from .base import carregar

        base = carregar()
    manipulador = type("ManipuladorComBase", (Manipulador,), {"base": base})
    servidor = ThreadingHTTPServer((host, porta), manipulador)
    servidor.daemon_threads = True
    servidor.verboso = verboso
    return servidor
