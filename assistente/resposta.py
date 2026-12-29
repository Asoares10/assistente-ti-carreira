"""Monta a resposta em modo local, sem modelo de linguagem.

Regra da casa: a resposta vem primeiro, o detalhe depois, e toda afirmação
que veio da base carrega a fonte. Quando a base não cobre a pergunta, o
assistente diz isso em vez de improvisar.
"""

from __future__ import annotations

from .base import Base

LIMITE_ENTRADAS = 2
PONTOS_MINIMOS = 4.0
COBERTURA_MINIMA = 0.5
PROPORCAO_SECUNDARIA = 0.6


def _formatar_entrada(entrada: dict, principal: bool) -> str:
    partes = []
    if principal:
        partes.append(f"**{entrada['titulo']}**")
        partes.append(entrada["resumo"].strip())
        partes.append(entrada["texto"].strip())
    else:
        temas = ", ".join(entrada.get("tema", [])[:3])
        partes.append(f"**Também pode ajudar:** {entrada['titulo']}" + (f" ({temas})" if temas else ""))

    if principal and entrada.get("confirmar"):
        partes.append("**Confirme antes de usar**")
        partes.extend(f"- {item}" for item in entrada["confirmar"])
    return "\n\n".join(partes)


def _fontes(achados: list[dict]) -> list[dict]:
    """Fontes da entrada principal: é ela que sustenta a resposta."""
    if not achados:
        return []
    return list(achados[0]["entrada"].get("fontes", []))


def _nao_sei(base: Base, pergunta: str) -> dict:
    por_area: dict[str, dict] = {}
    for entrada in base.entradas:
        por_area.setdefault(entrada.get("area", "geral"), entrada)
    exemplos = "; ".join(e["titulo"] for e in por_area.values())
    texto = (
        "Não tenho isso na base, e prefiro não improvisar.\n\n"
        f"O que eu cubro hoje inclui: {exemplos}.\n\n"
        "Se a pergunta for sobre salário, preço de curso ou exigência de vaga, "
        "o caminho é conferir na fonte: Robert Half, Glassdoor e o anúncio da própria vaga."
    )
    return {
        "resposta": texto,
        "fontes": [],
        "relacionados": [e["titulo"] for e in base.entradas[:5]],
        "cobertura": 0.0,
        "achados": [],
    }


def responder(pergunta: str, base: Base) -> dict:
    """Resposta local: base curada, com fonte e cobertura da pergunta."""
    pergunta = (pergunta or "").strip()
    if not pergunta:
        return _nao_sei(base, pergunta)

    achados = base.buscar(pergunta, limite=LIMITE_ENTRADAS)
    if (
        not achados
        or achados[0]["pontos"] < PONTOS_MINIMOS
        or achados[0]["cobertura"] < COBERTURA_MINIMA
    ):
        return _nao_sei(base, pergunta)

    principal = achados[0]["entrada"]
    blocos = [_formatar_entrada(principal, principal=True)]
    for achado in achados[1:]:
        # só entra como sugestão o que é próximo do assunto principal
        if achado["pontos"] < achados[0]["pontos"] * PROPORCAO_SECUNDARIA:
            continue
        blocos.append(_formatar_entrada(achado["entrada"], principal=False))

    # termo curto costuma ser verbo ("sair", "usar"): só vale avisar sobre assunto
    fora = [t for t in achados[0]["termos_fora"] if len(t) >= 5][:3]
    if fora:
        blocos.append(
            "Não achei nada na base sobre: " + ", ".join(fora) + ". "
            "Se for importante, vale conferir na fonte oficial."
        )

    relacionados = [
        e["titulo"]
        for e in base.entradas
        if e["id"] != principal["id"] and any(t in e.get("tema", []) for t in principal.get("tema", []))
    ][:3]

    return {
        "resposta": "\n\n".join(blocos),
        "fontes": _fontes(achados),
        "relacionados": relacionados,
        "cobertura": achados[0]["cobertura"],
        "achados": [{"id": a["entrada"]["id"], "pontos": a["pontos"], "cobertura": a["cobertura"]} for a in achados],
    }
