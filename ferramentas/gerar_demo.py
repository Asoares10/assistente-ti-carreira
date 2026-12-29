#!/usr/bin/env python3
"""Gera docs/index.html: a demo que roda no navegador, sem servidor.

A página sai com a base embutida, o CSS do projeto e o porte em JavaScript da
busca. Nada de CDN: o arquivo é autossuficiente e funciona aberto direto ou
publicado no GitHub Pages.

    python3 ferramentas/gerar_demo.py
"""

from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from assistente import busca, resposta  # noqa: E402
from assistente.base import carregar  # noqa: E402

PASTA = RAIZ / "ferramentas"
DESTINO = RAIZ / "docs" / "index.html"


def ler(caminho: pathlib.Path) -> str:
    return caminho.read_text(encoding="utf-8")


def json_para_script(dados) -> str:
    """JSON seguro dentro de <script>: fecha tag quebrada vira escape."""
    return json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")


def main() -> int:
    base = carregar()
    entradas = [
        {
            "id": e["id"],
            "titulo": e["titulo"],
            "tema": e.get("tema", []),
            "resumo": e["resumo"],
            "texto": e["texto"],
            "fontes": e.get("fontes", []),
            "confirmar": e.get("confirmar", []),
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
        "proporcaoSecundaria": resposta.PROPORCAO_SECUNDARIA,
    }

    html = ler(PASTA / "modelo-demo.html")
    trocas = {
        "{{CSS}}": ler(RAIZ / "assistente" / "web" / "estilo.css"),
        "{{BASE_JSON}}": json_para_script(entradas),
        "{{CONFIG_JSON}}": json_para_script(config),
        "{{BUSCA_JS}}": ler(PASTA / "busca-demo.js"),
        "{{APP_JS}}": ler(PASTA / "app-demo.js"),
        "{{QUANTIDADE}}": str(len(entradas)),
    }
    for marcador, conteudo in trocas.items():
        if marcador not in html:
            print(f"marcador ausente no modelo: {marcador}", file=sys.stderr)
            return 1
        html = html.replace(marcador, conteudo)

    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(html, encoding="utf-8")
    tamanho = DESTINO.stat().st_size / 1024
    print(f"gerado {DESTINO.relative_to(RAIZ)} ({tamanho:.0f} kB, {len(entradas)} assuntos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
