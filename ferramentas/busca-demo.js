/* Porte em JavaScript da busca do projeto, usado só na demo estática.
 *
 * A regra é a mesma do Python (assistente/busca.py): tokenização, radical,
 * stopword e pontuação BM25. A lista de stopword e os parâmetros vêm do
 * Python na hora de gerar a página, para não existirem duas verdades.
 * `ferramentas/paridade.py` compara o resultado dos dois e falha se
 * divergirem.
 */
(function (raiz) {
  "use strict";

  const PALAVRA = /[a-z0-9][a-z0-9+#._/-]*/g;

  function normalizar(texto) {
    return String(texto)
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function radical(palavra) {
    if (palavra.endsWith("coes") && palavra.length > 5) return palavra.slice(0, -4) + "cao";
    if (palavra.endsWith("ais") && palavra.length > 5) return palavra.slice(0, -3) + "al";
    if (palavra.endsWith("eis") && palavra.length > 5) return palavra.slice(0, -3) + "el";
    if (palavra.endsWith("ns") && palavra.length > 5) return palavra.slice(0, -2) + "m";
    if (palavra.endsWith("s") && palavra.length > 3) return palavra.slice(0, -1);
    return palavra;
  }

  function criarBuscador(config) {
    const stopwords = new Set(config.stopwords);
    const K1 = config.k1;
    const B = config.b;

    function termosComOriginal(texto) {
      const pares = [];
      const achados = normalizar(texto).match(PALAVRA) || [];
      for (let bruto of achados) {
        bruto = bruto.replace(/^[._/-]+/, "").replace(/[._/-]+$/, "");
        if (!bruto) continue;
        const raiz = radical(bruto);
        if (stopwords.has(raiz) || stopwords.has(bruto) || raiz.length < 2) continue;
        pares.push([raiz, bruto]);
      }
      return pares;
    }

    function tokenizar(texto) {
      return termosComOriginal(texto).map(([raiz]) => raiz);
    }

    function montarIndice(entradas) {
      const pesos = new Map();
      const textos = new Map();
      const documentosPorTermo = new Map();
      let somaTamanhos = 0;

      for (const entrada of entradas) {
        const contagem = new Map();
        const somar = (lista, peso) => {
          for (const termo of tokenizar(lista)) {
            contagem.set(termo, (contagem.get(termo) || 0) + peso);
          }
        };
        somar(entrada.titulo || "", 3);
        somar((entrada.tema || []).join(" "), 2);
        somar(entrada.resumo || "", 1.2);
        somar(entrada.texto || "", 1);

        let tamanho = 0;
        for (const valor of contagem.values()) tamanho += valor;
        somaTamanhos += tamanho;
        pesos.set(entrada.id, { contagem, tamanho });
        textos.set(
          entrada.id,
          normalizar([entrada.titulo || "", (entrada.tema || []).join(" "), entrada.resumo || "", entrada.texto || ""].join(" "))
        );
        for (const termo of contagem.keys()) {
          documentosPorTermo.set(termo, (documentosPorTermo.get(termo) || 0) + 1);
        }
      }

      const total = entradas.length;
      const tamanhoMedio = total ? somaTamanhos / total : 1;

      function idf(termo) {
        return Math.log((total + 1) / ((documentosPorTermo.get(termo) || 0) + 1)) + 1;
      }

      return { entradas, pesos, textos, idf, tamanhoMedio };
    }

    function buscar(indice, pergunta, limite) {
      const pares = termosComOriginal(pergunta);
      const termos = [];
      const original = new Map();
      for (const [raiz, forma] of pares) {
        if (!original.has(raiz)) original.set(raiz, forma);
        if (!termos.includes(raiz)) termos.push(raiz);
      }
      if (!termos.length) return [];

      const frase = termos.join(" ");
      const resultados = [];

      for (const entrada of indice.entradas) {
        const doc = indice.pesos.get(entrada.id);
        const casados = termos.filter((t) => doc.contagem.has(t));
        if (!casados.length) continue;

        let pontos = 0;
        for (const termo of casados) {
          const frequencia = doc.contagem.get(termo);
          const normalizacao = 1 - B + B * (doc.tamanho / indice.tamanhoMedio);
          pontos += (indice.idf(termo) * (frequencia * (K1 + 1))) / (frequencia + K1 * normalizacao);
        }
        if (casados.length > 1 && indice.textos.get(entrada.id).includes(frase)) pontos += 1.5;

        const cobertura = casados.length / termos.length;
        if (cobertura < config.coberturaMinima) continue;

        resultados.push({
          entrada,
          pontos: Math.round(pontos * 10000) / 10000,
          cobertura: Math.round(cobertura * 100) / 100,
          termos: casados,
          termos_fora: termos.filter((t) => !doc.contagem.has(t)).map((t) => original.get(t)),
        });
      }

      resultados.sort((a, b) => b.pontos - a.pontos || b.cobertura - a.cobertura);
      return resultados.slice(0, limite || config.limite);
    }

    return { buscar, montarIndice, tokenizar };
  }

  raiz.BuscaDemo = { criarBuscador, normalizar };
})(typeof window !== "undefined" ? window : globalThis);
