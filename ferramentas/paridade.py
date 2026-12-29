#!/usr/bin/env python3
"""Compara a busca do Python com o porte em JavaScript usado na demo.

A demo estática repete a lógica de busca em JavaScript. Repetir código é
risco, então este script roda as duas versões nas mesmas perguntas e falha
se discordarem. Precisa de node instalado; é verificação de desenvolvimento,
não requisito para usar o assistente.

    python3 ferramentas/paridade.py
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from assistente import busca, resposta  # noqa: E402
from assistente.base import carregar  # noqa: E402
from testes.test_resposta import CASOS, FORA_DO_ESCOPO  # noqa: E402

TOLERANCIA = 0.02


def main() -> int:
    base = carregar()
    entradas = [
        {
            "id": e["id"],
            "titulo": e["titulo"],
            "tema": e.get("tema", []),
            "resumo": e["resumo"],
            "texto": e["texto"],
            "area": e.get("area", "geral"),
        }
        for e in base.entradas
    ]
    config = {
        "stopwords": sorted(busca.STOPWORDS),
        "k1": busca.Indice.K1,
        "b": busca.Indice.B,
        "limite": resposta.LIMITE_ENTRADAS,
        "pontosMinimos": resposta.PONTOS_MINIMOS,
        "coberturaMinima": resposta.COBERTURA_MINIMA,
    }
    perguntas = [pergunta for pergunta, _ in CASOS] + list(FORA_DO_ESCOPO)

    with tempfile.TemporaryDirectory() as pasta:
        caminhos = {}
        for nome, dados in (("base", entradas), ("config", config), ("perguntas", perguntas)):
            caminho = pathlib.Path(pasta) / f"{nome}.json"
            caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
            caminhos[nome] = caminho

        try:
            bruto = subprocess.run(
                [
                    "node",
                    str(RAIZ / "ferramentas" / "paridade.js"),
                    str(caminhos["base"]),
                    str(caminhos["config"]),
                    str(caminhos["perguntas"]),
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
        except FileNotFoundError:
            print("node não está instalado; paridade não verificada", file=sys.stderr)
            return 2

    if bruto.returncode != 0:
        print("node falhou:", bruto.stderr.strip()[:500], file=sys.stderr)
        return 1

    resultado_js = {item["pergunta"]: item for item in json.loads(bruto.stdout)}

    divergencias = []
    for pergunta in perguntas:
        achados = base.buscar(pergunta, limite=resposta.LIMITE_ENTRADAS)
        aceita = (
            bool(achados)
            and achados[0]["pontos"] >= resposta.PONTOS_MINIMOS
            and achados[0]["cobertura"] >= resposta.COBERTURA_MINIMA
        )
        top_py = achados[0]["entrada"]["id"] if aceita else None
        pontos_py = achados[0]["pontos"] if achados else 0.0

        item = resultado_js[pergunta]
        if item["top"] != top_py or abs(item["pontos"] - pontos_py) > TOLERANCIA:
            divergencias.append((pergunta, top_py, item["top"], pontos_py, item["pontos"]))

    if divergencias:
        print(f"{len(divergencias)} divergência(s) entre Python e JavaScript:")
        for pergunta, top_py, top_js, pontos_py, pontos_js in divergencias:
            print(f"- {pergunta}: python={top_py} ({pontos_py}) js={top_js} ({pontos_js})")
        return 1

    print(f"paridade ok: {len(perguntas)} perguntas, mesma resposta nos dois")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
