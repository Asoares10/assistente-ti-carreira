"""Carrega a base de conhecimento e expõe a busca.

A base é um JSON versionado junto com o código: `base/conhecimento.json`.
Cada entrada diz de onde veio (`fontes`), quando foi revisada
(`atualizado_em`) e o que a pessoa precisa confirmar antes de usar
(`confirmar`). Sem isso, o assistente não tem como separar o que é fato
verificado do que é orientação.
"""

from __future__ import annotations

import json
import pathlib

from .busca import Indice

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CAMINHO_PADRAO = RAIZ / "base"

CAMPOS_OBRIGATORIOS = ("id", "titulo", "tema", "resumo", "texto", "fontes", "atualizado_em")


class ErroBase(Exception):
    """A base está ausente, quebrada ou fora do formato esperado."""


class Base:
    def __init__(self, entradas: list[dict]):
        self.entradas = entradas
        self.indice = Indice(entradas)

    def __len__(self) -> int:
        return len(self.entradas)

    def por_id(self, identificador: str) -> dict | None:
        for entrada in self.entradas:
            if entrada["id"] == identificador:
                return entrada
        return None

    def buscar(self, pergunta: str, limite: int = 3) -> list[dict]:
        return self.indice.buscar(pergunta, limite=limite)

    def assuntos(self) -> list[dict]:
        """Lista curta para a interface mostrar o que existe na base."""
        return [
            {"id": e["id"], "titulo": e["titulo"], "tema": e.get("tema", [])}
            for e in self.entradas
        ]

    def verificar(self) -> list[str]:
        """Problemas de integridade da base, em texto. Vazio quer dizer ok."""
        problemas = []
        vistos = set()
        for posicao, entrada in enumerate(self.entradas):
            for campo in CAMPOS_OBRIGATORIOS:
                if campo not in entrada:
                    problemas.append(f"entrada {posicao} sem o campo '{campo}'")
            identificador = entrada.get("id")
            if identificador in vistos:
                problemas.append(f"id repetido: {identificador}")
            vistos.add(identificador)
            for fonte in entrada.get("fontes", []):
                if not str(fonte.get("url", "")).startswith("http"):
                    problemas.append(f"{identificador}: fonte sem URL ({fonte.get('titulo')})")
        return problemas


def _ler_arquivo(caminho: pathlib.Path) -> list[dict]:
    try:
        bruto = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erro:
        raise ErroBase(f"JSON inválido em {caminho.name}: {erro}") from None
    entradas = bruto.get("entradas") if isinstance(bruto, dict) else bruto
    if not isinstance(entradas, list):
        raise ErroBase(f"{caminho.name} precisa de uma lista 'entradas'")
    area = bruto.get("area", "geral") if isinstance(bruto, dict) else "geral"
    for entrada in entradas:
        if isinstance(entrada.get("texto"), list):
            entrada["texto"] = "\n\n".join(str(linha) for linha in entrada["texto"])
        entrada.setdefault("area", area)
    return entradas


def carregar(caminho: str | pathlib.Path | None = None) -> Base:
    """Lê a base: uma pasta com vários JSON (o padrão) ou um arquivo só."""
    alvo = pathlib.Path(caminho) if caminho else CAMINHO_PADRAO
    if alvo.is_dir():
        arquivos = sorted(alvo.glob("*.json"))
        if not arquivos:
            raise ErroBase(f"nenhum JSON em {alvo}")
        entradas = [entrada for arquivo in arquivos for entrada in _ler_arquivo(arquivo)]
    else:
        if not alvo.exists():
            raise ErroBase(f"base não encontrada em {alvo}")
        entradas = _ler_arquivo(alvo)

    if not entradas:
        raise ErroBase("a base está vazia")

    base = Base(entradas)
    problemas = base.verificar()
    if problemas:
        raise ErroBase("base inválida: " + "; ".join(problemas))
    return base
