/* Interface do chat: sem biblioteca, sem CDN. Fala com /api/chat do servidor. */
(() => {
  "use strict";

  const conversa = document.getElementById("conversa");
  const formulario = document.getElementById("composer");
  const campo = document.getElementById("pergunta");
  const botao = document.getElementById("enviar");
  const limpar = document.getElementById("limpar");
  const estado = document.getElementById("estado");
  const estadoTexto = document.getElementById("estado-texto");
  const resumoBase = document.getElementById("resumo-base");
  const sugestoes = document.getElementById("sugestoes");

  const historico = [];
  let ocupado = false;

  const escapar = (texto) =>
    texto.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function inline(texto) {
    return texto
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/(https?:\/\/[^\s<]+[^\s<.,;:)])/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
  }

  /* Markdown mínimo: parágrafo, lista com - e lista numerada. O resto é texto. */
  function formatar(texto) {
    const linhas = escapar(texto).split("\n");
    const saida = [];
    let listaAberta = null;

    const fecharLista = () => {
      if (listaAberta) {
        saida.push(`</${listaAberta}>`);
        listaAberta = null;
      }
    };

    for (const linha of linhas) {
      const t = linha.trim();
      if (!t) {
        continue; // linha em branco não fecha a lista: mantém a numeração
      }
      const comMarcador = t.match(/^[-*]\s+(.*)$/);
      const numerada = t.match(/^\d+\.\s+(.*)$/);
      if (comMarcador || numerada) {
        const tipo = comMarcador ? "ul" : "ol";
        if (listaAberta !== tipo) {
          fecharLista();
          saida.push(`<${tipo}>`);
          listaAberta = tipo;
        }
        saida.push(`<li>${inline((comMarcador || numerada)[1])}</li>`);
        continue;
      }
      fecharLista();
      saida.push(`<p>${inline(t)}</p>`);
    }
    fecharLista();
    return saida.join("");
  }

  function rolar() {
    conversa.lastElementChild?.scrollIntoView({ behavior: "smooth", block: "end" });
  }

  function adicionarMensagem(papel, html) {
    const bloco = document.createElement("div");
    bloco.className = `mensagem mensagem--${papel}`;
    const corpo = document.createElement("div");
    corpo.className = "mensagem__corpo";
    corpo.innerHTML = html;
    bloco.appendChild(corpo);
    conversa.appendChild(bloco);
    rolar();
    return bloco;
  }

  function adicionarResposta(dados) {
    const bloco = adicionarMensagem("assistente", formatar(dados.resposta));

    if (dados.aviso) {
      const aviso = document.createElement("p");
      aviso.className = "aviso";
      aviso.textContent = dados.aviso;
      bloco.appendChild(aviso);
    }

    if (Array.isArray(dados.fontes) && dados.fontes.length) {
      const fontes = document.createElement("div");
      fontes.className = "fontes";
      const titulo = document.createElement("span");
      titulo.textContent = "Fontes";
      fontes.appendChild(titulo);
      for (const fonte of dados.fontes.slice(0, 4)) {
        const link = document.createElement("a");
        link.href = fonte.url;
        link.target = "_blank";
        link.rel = "noopener";
        link.textContent = fonte.titulo;
        fontes.appendChild(link);
      }
      bloco.appendChild(fontes);
    }

    const meta = document.createElement("div");
    meta.className = "meta";
    const modo = document.createElement("span");
    modo.className = "meta__modo";
    modo.textContent = dados.modo === "ia" ? "IA + base" : "base local";
    meta.appendChild(modo);
    if (typeof dados.cobertura === "number" && dados.cobertura > 0) {
      const cobertura = document.createElement("span");
      cobertura.textContent = `termos da pergunta cobertos: ${Math.round(dados.cobertura * 100)}%`;
      meta.appendChild(cobertura);
    }
    bloco.appendChild(meta);
  }

  async function perguntar(texto) {
    if (ocupado || !texto.trim()) return;
    ocupado = true;
    botao.disabled = true;
    sugestoes.hidden = true;

    adicionarMensagem("usuario", `<p>${escapar(texto)}</p>`);
    historico.push({ papel: "usuario", texto });

    const espera = adicionarMensagem(
      "assistente",
      '<span class="digitando" aria-label="respondendo"><span></span><span></span><span></span></span>'
    );

    try {
      const resposta = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pergunta: texto, historico: historico.slice(-8) }),
      });
      const dados = await resposta.json().catch(() => ({}));
      espera.remove();
      if (!resposta.ok) {
        adicionarMensagem("assistente", `<p>Não consegui responder: ${escapar(dados.erro || resposta.status)}</p>`);
        return;
      }
      adicionarResposta(dados);
      historico.push({ papel: "assistente", texto: dados.resposta });
    } catch (erro) {
      espera.remove();
      adicionarMensagem(
        "assistente",
        "<p>O servidor não respondeu. Ele ainda está no ar? Se a página foi aberta como arquivo, rode <code>python3 assistente.py</code>.</p>"
      );
    } finally {
      ocupado = false;
      botao.disabled = false;
      campo.focus();
    }
  }

  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    const texto = campo.value.trim();
    campo.value = "";
    campo.style.height = "auto";
    perguntar(texto);
  });

  campo.addEventListener("keydown", (evento) => {
    if (evento.key === "Enter" && !evento.shiftKey) {
      evento.preventDefault();
      formulario.requestSubmit();
    }
  });

  campo.addEventListener("input", () => {
    campo.style.height = "auto";
    campo.style.height = `${Math.min(campo.scrollHeight, 160)}px`;
  });

  sugestoes.addEventListener("click", (evento) => {
    const alvo = evento.target.closest(".sugestao");
    if (alvo) perguntar(alvo.textContent.trim());
  });

  limpar.addEventListener("click", () => {
    historico.length = 0;
    conversa.innerHTML = "";
    sugestoes.hidden = false;
    adicionarMensagem(
      "assistente",
      "<p>Conversa limpa. Pergunte sobre suporte, infraestrutura, certificação, currículo ou salário.</p>"
    );
    campo.focus();
  });

  async function carregarEstado() {
    try {
      const resposta = await fetch("/api/saude");
      const dados = await resposta.json();
      const comIa = dados.modo === "ia";
      estado.classList.add(comIa ? "estado--ia" : "estado--local");
      estadoTexto.textContent = comIa ? `IA ativa (${dados.modelo})` : "modo local, sem chave";
      estado.title = comIa
        ? "As respostas são redigidas por um modelo, a partir da base"
        : "Sem chave de API: as respostas vêm direto da base curada";
      resumoBase.textContent = `${dados.entradas} assuntos na base`;
    } catch {
      estadoTexto.textContent = "servidor offline";
      resumoBase.textContent = "sem conexão com o servidor";
    }
  }

  carregarEstado();
  campo.focus();
})();
