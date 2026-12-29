#!/usr/bin/env python3
"""Gera exemplos/transcricao.md a partir do próprio programa.

A transcrição no repositório é saída real, não texto escrito à mão. Se a base
mudar, rode de novo para ela não envelhecer.

    python3 ferramentas/gerar_transcricao.py
"""

from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from assistente.base import carregar  # noqa: E402
from assistente.resposta import responder  # noqa: E402

PERGUNTAS = [
    "Como sair do N1 para o N2?",
    "Quanto ganha um analista de suporte pleno em São Paulo?",
    "Como investigar uma integração que está dando timeout?",
    "Como negociar salário na entrevista?",
    "Qual a melhor pizza de São Paulo?",
]


def main() -> int:
    base = carregar()
    partes = [
        "# Conversa de exemplo",
        "",
        "Saída real do programa em modo local (sem chave de API), gerada por "
        "`ferramentas/gerar_transcricao.py`. As respostas longas aparecem completas, "
        "como o assistente devolve.",
        "",
    ]
    for pergunta in PERGUNTAS:
        resultado = responder(pergunta, base)
        partes.append(f"## {pergunta}")
        partes.append("")
        partes.append(resultado["resposta"])
        if resultado["fontes"]:
            partes.append("")
            partes.append("**Fontes**")
            partes.extend(f"- [{f['titulo']}]({f['url']})" for f in resultado["fontes"])
        partes.append("")
        partes.append(
            f"*{len(resultado['achados'])} entrada(s) usada(s), "
            f"cobertura da pergunta: {int(resultado['cobertura'] * 100)}%*"
        )
        partes.append("")

    destino = RAIZ / "exemplos" / "transcricao.md"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text("\n".join(partes), encoding="utf-8")
    print(f"gerado {destino.relative_to(RAIZ)} ({len(PERGUNTAS)} perguntas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
