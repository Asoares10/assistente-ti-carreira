"""Busca por palavra-chave na base de conhecimento.

Sem dependencia externa: tokenizacao simples, peso por raridade (idf) e
normalizacao pelo tamanho da entrada. Nao e um modelo semantico, casa
palavra e nao sentido. Por isso a resposta sempre mostra quantos termos da
pergunta foram encontrados, e o que ficou de fora aparece em vez de virar
conclusao.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

STOPWORDS = frozenset(
    """
    a o as os um uma uns umas de do da dos das em no na nos nas por para pra
    com sem sob sobre entre ate que quem qual quais quando como onde porque
    porquê se ja e ou mas tambem ao aos meu minha meus minhas seu sua seus
    suas eu tu ele ela eles elas nos voce vocês me te lhe nos mais menos
    muito pouco ser sou e sao foi era fui tem tenho tem têm ter havia ha
    isso isto aquilo este esta esse essa aquele aquela dele dela disso disto
    nisso naquilo la ai aqui entao assim so ainda bem pode posso queria quero
    preciso gostaria favor obrigado obrigada ola oi bom boa dia tarde noite
    tipo cara gente ti fazer faz usar funciona funcionam vou vai dar consigo devo
    deveria saber vale pena tirar acho acha seria existe existem precisa
    """.split()
)

_PALAVRA = re.compile(r"[a-z0-9][a-z0-9+#._/-]*")


def normalizar(texto: str) -> str:
    """Minusculas e sem acento, para que 'certificação' e 'certificacao' casem."""
    decomposto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn")


def _radical(palavra: str) -> str:
    """Corta plural obvio. Cobre o suficiente para a busca, nao e morfologia."""
    if palavra.endswith("coes") and len(palavra) > 5:
        return palavra[:-4] + "cao"
    if palavra.endswith("ais") and len(palavra) > 5:
        return palavra[:-3] + "al"
    if palavra.endswith("eis") and len(palavra) > 5:
        return palavra[:-3] + "el"
    if palavra.endswith("ns") and len(palavra) > 5:
        return palavra[:-2] + "m"
    if palavra.endswith("s") and len(palavra) > 3:
        return palavra[:-1]
    return palavra


def termos_com_original(texto: str) -> list[tuple[str, str]]:
    """Pares (radical, forma original), na ordem em que aparecem no texto."""
    pares = []
    for bruto in _PALAVRA.findall(normalizar(texto)):
        bruto = bruto.strip("._-/")
        if not bruto:
            continue
        raiz = _radical(bruto)
        if raiz in STOPWORDS or bruto in STOPWORDS or len(raiz) < 2:
            continue
        pares.append((raiz, bruto))
    return pares


def tokenizar(texto: str) -> list[str]:
    """Devolve os termos uteis de um texto, sem stopword, no radical."""
    return [raiz for raiz, _ in termos_com_original(texto)]


class Indice:
    """Indice invertido leve, com peso BM25 sobre as entradas da base."""

    K1 = 1.4
    B = 0.65

    def __init__(self, entradas: list[dict]):
        self.entradas = list(entradas)
        self._pesos: dict[str, Counter] = {}
        self._documentos_por_termo: Counter = Counter()
        self._texto_normalizado: dict[str, str] = {}

        for entrada in self.entradas:
            pesos: Counter = Counter()
            for termo in tokenizar(entrada.get("titulo", "")):
                pesos[termo] += 3.0
            for termo in tokenizar(" ".join(entrada.get("tema", []))):
                pesos[termo] += 2.0
            for termo in tokenizar(entrada.get("resumo", "")):
                pesos[termo] += 1.2
            for termo in tokenizar(entrada.get("texto", "")):
                pesos[termo] += 1.0
            self._pesos[entrada["id"]] = pesos
            self._texto_normalizado[entrada["id"]] = normalizar(
                " ".join(
                    [
                        entrada.get("titulo", ""),
                        " ".join(entrada.get("tema", [])),
                        entrada.get("resumo", ""),
                        entrada.get("texto", ""),
                    ]
                )
            )
            for termo in pesos:
                self._documentos_por_termo[termo] += 1

        tamanhos = [sum(pesos.values()) for pesos in self._pesos.values()]
        self._tamanho = {e["id"]: sum(self._pesos[e["id"]].values()) for e in self.entradas}
        self._tamanho_medio = (sum(tamanhos) / len(tamanhos)) if tamanhos else 1.0

    def idf(self, termo: str) -> float:
        """Peso de um termo: quanto mais raro na base, mais ele identifica."""
        total = len(self.entradas)
        return math.log((total + 1) / (self._documentos_por_termo.get(termo, 0) + 1)) + 1.0

    def buscar(self, pergunta: str, limite: int = 3, cobertura_minima: float = 0.34) -> list[dict]:
        """Entradas mais provaveis para a pergunta, com a cobertura de termos."""
        pares = termos_com_original(pergunta)
        termos = list(dict.fromkeys(raiz for raiz, _ in pares))
        if not termos:
            return []
        original = {}
        for raiz, forma in pares:
            original.setdefault(raiz, forma)

        frase = " ".join(termos)
        resultados = []
        for entrada in self.entradas:
            pesos = self._pesos[entrada["id"]]
            casados = [t for t in termos if t in pesos]
            if not casados:
                continue
            tamanho = self._tamanho[entrada["id"]]
            pontos = 0.0
            for termo in casados:
                frequencia = pesos[termo]
                normalizacao = 1.0 - self.B + self.B * (tamanho / self._tamanho_medio)
                pontos += self.idf(termo) * (frequencia * (self.K1 + 1)) / (
                    frequencia + self.K1 * normalizacao
                )
            if len(casados) > 1 and frase in self._texto_normalizado[entrada["id"]]:
                pontos += 1.5
            cobertura = len(casados) / len(termos)
            if cobertura < cobertura_minima:
                continue
            resultados.append(
                {
                    "entrada": entrada,
                    "pontos": round(pontos, 4),
                    "cobertura": round(cobertura, 2),
                    "termos": casados,
                    "termos_fora": [original[t] for t in termos if t not in pesos],
                }
            )

        resultados.sort(key=lambda r: (-r["pontos"], -r["cobertura"]))
        return resultados[:limite]
