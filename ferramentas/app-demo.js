/* Demo estática: mesma busca, mesma formatação de resposta, sem servidor.
 *
 * Serve para o GitHub Pages: quem abre a página conversa com a base curada
 * sem instalar nada e sem chave de API. O modo com modelo de linguagem só
 * existe rodando o projeto localmente (python3 assistente.py).
 */
(() => {
  "use strict";

  const { criarBuscador } = window.BuscaDemo;
  const base = window.BASE_CONHECIMENTO;
  const config = window.CONFIG_BUSCA;
  const buscador = criarBuscador(config);
  const indice = buscador.montarIndice(base);

  const conversa = document.getElementById("conversa");
  const formulario = document.getElementById("composer");
  const campo = document.getElementById("pergunta");
  const botao = document.getElementById("enviar");
  const limpar = document.getElementById("limpar");
  const sugestoes = document.getElementById("sugestoes");

  const escapar = (texto) =>
    String(texto).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function inline(texto) {
    return texto
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/(https?:\/\/[^\s<]+[^\s<.,;:)])/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
  }

  function formatar(texto) {
    const saida = [];
    let listaAberta = null;
    const fechar = () => {
      if (listaAberta) {
        saida.push(`</${listaAberta}>`);
        listaAberta = null;
      }
    };
    for (const linha of escapar(texto).split("\n")) {
      const t = linha.trim();
      if (!t) {
        continue; // linha em branco não fecha a lista: mantém a numeração
      }
      const marcador = t.match(/^[-*]\s+(.*)$/);
      const numerada = t.match(/^\d+\.\s+(.*)$/);
      if (marcador || numerada) {
        const tipo = marcador ? "ul" : "ol";
        if (listaAberta !== tipo) {
          fechar();
          saida.push(`<${tipo}>`);
          listaAberta = tipo;
        }
        saida.push(`<li>${inline((marcador || numerada)[1])}</li>`);
        continue;
      }
      fechar();
      saida.push(`<p>${inline(t)}</p>`);
    }
    fechar();
    return saida.join("");
  }

  function formatarEntrada(entrada, principal) {
    const partes = [];
    if (principal) {
      partes.push(`**${entrada.titulo}**`, entrada.resumo.trim(), entrada.texto.trim());
    } else {
      const temas = (entrada.tema || []).slice(0, 3).join(", ");
      partes.push(`**Também pode ajudar:** ${entrada.titulo}` + (temas ? ` (${temas})` : ""));
    }
    if (principal && entrada.confirmar && entrada.confirmar.length) {
      partes.push("**Confirme antes de usar**");
      partes.push(entrada.confirmar.map((item) => `- ${item}`).join("\n"));
    }
    return partes.join("\n\n");
  }

  function naoSei() {
    const porArea = new Map();
    for (const entrada of base) {
      if (!porArea.has(entrada.area)) porArea.set(entrada.area, entrada.titulo);
    }
    return (
      "Não tenho isso na base, e prefiro não improvisar.\n\n" +
      `O que eu cubro hoje inclui: ${[...porArea.values()].join("; ")}.\n\n` +
      "Se a pergunta for sobre salário, preço de curso ou exigência de vaga, o caminho é conferir na fonte: " +
      "Robert Half, Glassdoor e o anúncio da própria vaga."
    );
  }

  function responder(pergunta) {
    const achados = buscador.buscar(indice, pergunta, config.limite);
    if (!achados.length || achados[0].pontos < config.pontosMinimos || achados[0].cobertura < config.coberturaMinima) {
      return { resposta: naoSei(), fontes: [], cobertura: 0, achados: [] };
    }
    const blocos = [formatarEntrada(achados[0].entrada, true)];
    for (const achado of achados.slice(1)) {
      if (achado.pontos < achados[0].pontos * config.proporcaoSecundaria) continue;
      blocos.push(formatarEntrada(achado.entrada, false));
    }
    const fora = (achados[0].termos_fora || []).filter((t) => t.length >= 5).slice(0, 3);
    if (fora.length) {
      blocos.push(
        `Não achei nada na base sobre: ${fora.join(", ")}. ` +
          "Se for importante, vale conferir na fonte oficial."
      );
    }
    const fontes = (achados[0].entrada.fontes || []).slice();
    return { resposta: blocos.join("\n\n"), fontes, cobertura: achados[0].cobertura, achados };
  }

  function rolar() {
    conversa.lastElementChild?.scrollIntoView({ behavior: "smooth", block: "end" });
  }

  function adicionar(papel, html) {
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

  function perguntar(texto) {
    const pergunta = String(texto || "").trim();
    if (!pergunta) return;
    sugestoes.hidden = true;
    adicionar("usuario", `<p>${escapar(pergunta)}</p>`);

    const resultado = responder(pergunta);
    const bloco = adicionar("assistente", formatar(resultado.resposta));

    if (resultado.fontes.length) {
      const fontes = document.createElement("div");
      fontes.className = "fontes";
      const titulo = document.createElement("span");
      titulo.textContent = "Fontes";
      fontes.appendChild(titulo);
      for (const fonte of resultado.fontes.slice(0, 4)) {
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
    modo.textContent = "demo estática, sem IA";
    meta.appendChild(modo);
    if (resultado.cobertura > 0) {
      const cobertura = document.createElement("span");
      cobertura.textContent = `termos da pergunta cobertos: ${Math.round(resultado.cobertura * 100)}%`;
      meta.appendChild(cobertura);
    }
    bloco.appendChild(meta);
  }

  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    const texto = campo.value;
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
    conversa.innerHTML = "";
    sugestoes.hidden = false;
    adicionar("assistente", "<p>Conversa limpa. Pergunte sobre suporte, infraestrutura, certificação, currículo ou salário.</p>");
    campo.focus();
  });

  campo.focus();
})();
