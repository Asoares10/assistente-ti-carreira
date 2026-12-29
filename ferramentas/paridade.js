/* Confere se o porte em JavaScript da busca dá o mesmo resultado do Python.
 * Uso: node ferramentas/paridade.js base.json config.json perguntas.json
 */
"use strict";

const fs = require("fs");

require("./busca-demo.js");
const { criarBuscador } = globalThis.BuscaDemo;

const [caminhoBase, caminhoConfig, caminhoPerguntas] = process.argv.slice(2);
const base = JSON.parse(fs.readFileSync(caminhoBase, "utf8"));
const config = JSON.parse(fs.readFileSync(caminhoConfig, "utf8"));
const perguntas = JSON.parse(fs.readFileSync(caminhoPerguntas, "utf8"));

const buscador = criarBuscador(config);
const indice = buscador.montarIndice(base);

const saida = perguntas.map((pergunta) => {
  const achados = buscador.buscar(indice, pergunta, config.limite);
  const aceita =
    achados.length > 0 &&
    achados[0].pontos >= config.pontosMinimos &&
    achados[0].cobertura >= config.coberturaMinima;
  return {
    pergunta,
    top: aceita ? achados[0].entrada.id : null,
    pontos: achados.length ? achados[0].pontos : 0,
  };
});

process.stdout.write(JSON.stringify(saida));
