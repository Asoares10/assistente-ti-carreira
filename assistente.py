#!/usr/bin/env python3
"""Assistente de TI e carreira: ponto de entrada.

    python3 assistente.py                          # chat em http://127.0.0.1:8000
    python3 assistente.py --porta 8080 --abrir      # outra porta, abre o navegador
    python3 assistente.py --pergunta "o que é SLA?" # resposta no terminal
    python3 assistente.py --verificar-base          # checa a base de conhecimento

Sem chave de API, responde pela base local. Com LLM_API_KEY, usa o modelo
para redigir em cima das entradas encontradas. Ver README.
"""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser

from assistente import llm
from assistente.base import ErroBase, carregar
from assistente.prompt import PROMPT_SISTEMA, montar_contexto
from assistente.resposta import responder
from assistente.servidor import criar_servidor


def responder_no_terminal(base, pergunta: str, usar_ia: bool) -> tuple[str, str]:
    """Mesma lógica do servidor, em texto para o terminal."""
    achados = base.buscar(pergunta, limite=3)
    local = responder(pergunta, base)

    if usar_ia and llm.disponivel():
        instrucoes = PROMPT_SISTEMA.format(contexto=montar_contexto(achados))
        try:
            return llm.perguntar(pergunta, instrucoes), "ia"
        except llm.ErroLLM as erro:
            print(f"[aviso] IA indisponível: {erro}", file=sys.stderr)

    texto = local["resposta"]
    if local["fontes"]:
        texto += "\n\nFontes:\n" + "\n".join(f"- {f['titulo']}: {f['url']}" for f in local["fontes"])
    return texto, "local"


def main(argv: list[str] | None = None) -> int:
    analisador = argparse.ArgumentParser(
        description="Assistente de chat sobre TI, suporte e carreira em TI.",
    )
    analisador.add_argument("-p", "--pergunta", help="responde uma pergunta e sai")
    analisador.add_argument("--porta", type=int, default=8000, help="porta do servidor (padrão 8000)")
    analisador.add_argument("--host", default="127.0.0.1", help="endereço do servidor (padrão 127.0.0.1)")
    analisador.add_argument("--abrir", action="store_true", help="abre o navegador ao subir")
    analisador.add_argument("--sem-ia", action="store_true", help="força o modo local mesmo com chave configurada")
    analisador.add_argument("--verificar-base", action="store_true", help="valida a base e sai")
    analisador.add_argument("--verboso", action="store_true", help="mostra cada requisição no terminal")
    argumentos = analisador.parse_args(argv)

    try:
        base = carregar()
    except ErroBase as erro:
        print(f"erro na base: {erro}", file=sys.stderr)
        return 2

    if argumentos.verificar_base:
        problemas = base.verificar()
        if problemas:
            print("base com problema:")
            for problema in problemas:
                print(f"- {problema}")
            return 1
        com_fonte = sum(1 for e in base.entradas if e.get("fontes"))
        print(f"base ok: {len(base)} entradas, {com_fonte} com fonte, {len({t for e in base.entradas for t in e['tema']})} temas")
        return 0

    if argumentos.sem_ia:
        os.environ.pop("LLM_API_KEY", None)

    if argumentos.pergunta:
        texto, modo = responder_no_terminal(base, argumentos.pergunta, not argumentos.sem_ia)
        print(texto)
        print(f"\n[{modo}]", file=sys.stderr)
        return 0

    servidor = criar_servidor(argumentos.host, argumentos.porta, base, argumentos.verboso)
    modo = "IA" if llm.disponivel() else "base local, sem chave de API"
    endereco = f"http://{argumentos.host}:{argumentos.porta}"
    print(f"Assistente no ar em {endereco}  ({modo}, {len(base)} assuntos)")
    print("Ctrl+C para parar.")
    if argumentos.abrir:
        webbrowser.open(endereco)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\ntchau")
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
