"""Cliente opcional para um provedor compatível com a API da OpenAI.

Sem chave configurada o projeto funciona igual, só que respondendo pela
base local. Com chave, o modelo recebe a pergunta, o histórico curto e as
entradas da base que a busca encontrou, e redige em cima disso.

Variáveis de ambiente:
    LLM_API_KEY   chave do provedor (sem ela, modo local)
    LLM_URL       endpoint de chat completions (padrão: Groq)
    LLM_MODELO    nome do modelo (padrão: llama-3.3-70b-versatile)
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

URL_PADRAO = "https://api.groq.com/openai/v1/chat/completions"
MODELO_PADRAO = "llama-3.3-70b-versatile"


class ErroLLM(Exception):
    """Falha ao falar com o provedor. Quem chama decide cair para o modo local."""


def configuracao() -> dict:
    return {
        "chave": os.environ.get("LLM_API_KEY", "").strip(),
        "url": os.environ.get("LLM_URL", URL_PADRAO).strip() or URL_PADRAO,
        "modelo": os.environ.get("LLM_MODELO", MODELO_PADRAO).strip() or MODELO_PADRAO,
    }


def disponivel() -> bool:
    return bool(configuracao()["chave"])


def perguntar(
    pergunta: str,
    instrucoes: str,
    historico: list[dict] | None = None,
    timeout: float = 60.0,
) -> str:
    """Manda a pergunta para o provedor e devolve o texto da resposta."""
    cfg = configuracao()
    if not cfg["chave"]:
        raise ErroLLM("sem LLM_API_KEY configurada")

    mensagens = [{"role": "system", "content": instrucoes}]
    for turno in (historico or [])[-6:]:
        texto = str(turno.get("texto", "")).strip()
        if not texto:
            continue
        papel = "user" if turno.get("papel") == "usuario" else "assistant"
        mensagens.append({"role": papel, "content": texto[:4000]})
    mensagens.append({"role": "user", "content": pergunta})

    corpo = json.dumps(
        {
            "model": cfg["modelo"],
            "messages": mensagens,
            "temperature": 0.3,
            "max_tokens": 900,
        }
    ).encode("utf-8")

    requisicao = urllib.request.Request(
        cfg["url"],
        data=corpo,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cfg['chave']}",
            "User-Agent": "assistente-ti-carreira/1.0",
        },
    )

    try:
        with urllib.request.urlopen(requisicao, timeout=timeout) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", errors="replace")[:300]
        raise ErroLLM(f"o provedor respondeu {erro.code}: {detalhe}") from None
    except urllib.error.URLError as erro:
        raise ErroLLM(f"não consegui falar com o provedor: {erro.reason}") from None
    except (TimeoutError, OSError) as erro:
        raise ErroLLM(f"o provedor não respondeu a tempo: {erro}") from None
    except json.JSONDecodeError:
        raise ErroLLM("o provedor devolveu algo que não é JSON") from None

    try:
        texto = dados["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ErroLLM("a resposta do provedor veio sem o campo esperado") from None

    if not isinstance(texto, str) or not texto.strip():
        raise ErroLLM("o provedor devolveu uma resposta vazia")
    return texto.strip()
