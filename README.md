# assistente-ti-carreira

Chat sobre suporte, infraestrutura e carreira em TI que responde a partir de uma base curada em português e mostra de onde veio cada informação. Python puro, sem dependência e sem chave de API.

![Chat respondendo sobre certificações](docs/captura-chat.png)

## Como rodar

```bash
git clone https://github.com/Asoares10/assistente-ti-carreira.git
cd assistente-ti-carreira
python3 assistente.py
```

Abre em `http://127.0.0.1:8000`. Sem instalar nada: só a biblioteca padrão do Python (3.10 ou mais novo).

Pelo terminal, sem servidor:

```bash
python3 assistente.py --pergunta "vale tirar ITIL 4 Foundation"
```

Sem clonar, tem a demo estática em [`docs/index.html`](docs/index.html): a mesma base e a mesma busca, rodando no navegador.

## Por que existe

Quem trabalha em suporte e sustentação responde as mesmas perguntas: qual certificação pesa para essa vaga, quanto paga um pleno em São Paulo, como investigar uma integração que estourou o tempo limite, vale a pena sair do CLT para PJ. As respostas que circulam em grupo de WhatsApp envelhecem e ninguém sabe de onde vieram.

Um chatbot genérico responde essas perguntas com convicção e erra o número. Este projeto faz o contrário: cada afirmação vem de uma entrada da base, com fonte e data, e o que a base não cobre o assistente diz que não sabe. Com uma chave de API, o mesmo conteúdo é redigido por um modelo de linguagem, que continua obrigado a usar a base e a citar a fonte.

## Como funciona

1. **Base curada** (`base/*.json`): 24 assuntos em três arquivos, carreira, mercado e técnico. Cada entrada tem resumo, texto, tema, fontes com URL, o que a pessoa precisa confirmar e a data da revisão. Fonte sem URL não passa na validação.
2. **Busca** (`assistente/busca.py`): tokenização sem acento, corte de plural, remoção de palavra vazia e pontuação BM25 com peso maior para título e tema. Também mede a cobertura: quantos termos da pergunta a entrada realmente cobre.
3. **Resposta** (`assistente/resposta.py`): resposta primeiro, detalhe depois, confirmação no fim. Se a cobertura ficar abaixo de 50%, ou a pontuação for baixa, a resposta é "não tenho isso na base" e uma lista do que existe. Melhor recusar que inventar.
4. **Servidor** (`assistente/servidor.py`): `http.server` da biblioteca padrão, com API em `/api/chat` e `/api/saude`. A interface em `assistente/web/` é HTML, CSS e JavaScript sem CDN, então funciona offline.
5. **Modo IA, opcional** (`assistente/llm.py` e `assistente/prompt.py`): com `LLM_API_KEY` configurada, o modelo recebe a pergunta, o histórico curto e as entradas encontradas, e redige em cima disso. As instruções proíbem inventar salário, preço, data e requisito de vaga. Sem chave, ou se o provedor falhar, o servidor cai no modo local e avisa na resposta.

## O que ele responde

**Carreira**: níveis de suporte (N1 a N3), currículo, LinkedIn, entrevista comportamental, portfólio, primeira vaga, faculdade ou certificação.

**Mercado**: faixas salariais de São Paulo, negociação de pretensão, CLT ou PJ, plantão e sobreaviso, tendências, IA no suporte, sustentação em telecom e financeiro, inglês.

**Técnico**: investigação de integração com timeout, certificações, Oracle SQL e PL/SQL, Linux e shell, Control-M, observabilidade, cloud para quem vem de sustentação, transição para DevOps ou SRE, como avaliar um curso.

## Modo IA (opcional)

O padrão é o Groq, que tem cota gratuita. Qualquer serviço compatível com a API da OpenAI funciona.

```bash
export LLM_API_KEY="sua-chave"          # crie em console.groq.com
python3 assistente.py
```

Variáveis: `LLM_API_KEY`, `LLM_URL` (para trocar de provedor ou apontar para um modelo local) e `LLM_MODELO`. Para forçar o modo local mesmo com chave configurada: `python3 assistente.py --sem-ia`.

## Exemplo de saída

```
$ python3 assistente.py --pergunta "vale tirar ITIL 4 Foundation"

**Certificações que pesam em suporte e sustentação**

Escolha pela vaga que você quer, não pela lista mais bonita: ITIL para
atendimento, Oracle SQL para banco, LPIC-1 para Linux, fundamentos de nuvem
para infraestrutura.

As que aparecem em anúncio de suporte e sustentação, com o emissor:

- **ITIL 4 Foundation** (PeopleCert): vocabulário de incidente, problema,
  mudança e SLA. É a que mais aparece em service desk e ajuda na entrevista,
  mesmo sem exigência formal.
- **Oracle Database SQL, exame 1Z0-071** (Oracle University): dá a
  certificação Oracle Database SQL Certified Associate. Peso alto em vaga
  que pede PL/SQL.
- **LPIC-1** (Linux Professional Institute): dois exames, 101-500 e 102-500,
  90 minutos e 60 questões cada, sem pré-requisito.
  (...)

**Confirme antes de usar**

- Preço, validade e idioma mudam. Confira no site do emissor antes de comprar
  voucher.
- Certificação não substitui experiência na entrevista técnica. Ela abre a
  porta, não passa na conversa.

Fontes:
- ITIL 4 Foundation, PeopleCert: https://www.peoplecert.org/...
- Oracle Database SQL, exame 1Z0-071: https://education.oracle.com/...
- LPIC-1, Linux Professional Institute: https://www.lpi.org/...
```

E quando não sabe:

```
$ python3 assistente.py --pergunta "qual a melhor pizza de São Paulo"

Não tenho isso na base, e prefiro não improvisar.

O que eu cubro hoje inclui: De N1 a N3: o que muda em cada nível de suporte;
Quanto ganha quem trabalha com suporte e infraestrutura em São Paulo;
Certificações que pesam em suporte e sustentação.
```

## Testes

```bash
python3 -m unittest discover -s testes -t .
```

30 testes, todos de biblioteca padrão. Os que importam:

- `testes/test_resposta.py` guarda a régua do projeto: 16 perguntas com a entrada que deve vir em primeiro lugar e 5 perguntas fora do escopo, que precisam ser recusadas. Se a busca mudar de comportamento ou uma entrada desaparecer, o teste acusa.
- `testes/test_servidor.py` sobe o servidor numa porta livre, conversa por HTTP e confere página, API, erro de entrada e rota inexistente.
- `testes/test_busca.py` cobre tokenização, plural, stopword e pontuação.
- `testes/test_llm.py` usa um provedor de mentira para testar o modo IA e a queda para o modo local quando o provedor falha.

## Demo estática

`docs/index.html` é gerada, não escrita à mão:

```bash
python3 ferramentas/gerar_demo.py
```

Ela carrega a base embutida e um porte em JavaScript da mesma busca, para funcionar sem servidor e sem chave. Como repetir lógica é risco, o porte é conferido contra o Python:

```bash
python3 ferramentas/paridade.py     # precisa de node
```

O script roda as duas versões nas mesmas 21 perguntas e falha se a resposta ou a pontuação divergirem.

## Decisões de projeto

- **Base curada em vez de "sabe tudo".** Um assistente de carreira que erra salário é pior que um que diz não saber. A base é pequena de propósito: 24 assuntos que eu consigo defender numa entrevista.
- **Cobertura exposta na resposta.** A busca casa palavra, não sentido. Mostrar quantos termos da pergunta foram encontrados é a forma honesta de dizer o quanto confiar naquela resposta.
- **Número sempre com fonte e data.** As faixas salariais vêm do Guia Salarial 2027 da Robert Half, com a data da consulta e um aviso para conferir na vaga. Nenhum número foi estimado por mim.
- **Biblioteca padrão.** O projeto roda em qualquer máquina com Python, sem `pip install`. Para um projeto de portfólio, isso vale mais que usar framework.
- **Modo IA opcional e visível.** A interface mostra se a resposta veio da base local ou de um modelo, e o servidor cai para o modo local se o provedor falhar, em vez de mostrar erro.

## Limites

- A busca é por palavra, não semântica. Pergunta fora do tema pode cair num assunto próximo, e é por isso que a resposta mostra a cobertura e o que ficou de fora.
- A base tem 24 assuntos. Pergunta de outra área recebe "não tenho isso na base".
- No modo IA, o modelo pode errar mesmo com a base no contexto. As instruções proíbem número sem fonte, mas a conferência final é de quem lê.
- O assistente não busca na web. Fonte é a base e os links dela.
- Nenhum dado pessoal na base: são orientações gerais, sem cliente, empresa ou caso real identificável.

## Estrutura

```
assistente.py              entrada: servidor, terminal e validação da base
assistente/
  base.py                  carrega e valida a base
  busca.py                 tokenização e pontuação BM25
  resposta.py              monta a resposta local
  prompt.py                instruções e contexto do modo IA
  llm.py                   cliente do provedor (opcional)
  servidor.py              HTTP, API e arquivos estáticos
  web/                     interface (HTML, CSS, JS sem CDN)
base/
  carreira.json            trilha, currículo, entrevista, portfólio
  mercado.json             salário, negociação, CLT ou PJ, tendências
  tecnico.json             certificação, banco, Linux, cloud, DevOps
testes/                    30 testes com unittest
ferramentas/
  gerar_demo.py            gera docs/index.html
  busca-demo.js            porte da busca para a demo
  app-demo.js              interface da demo
  modelo-demo.html         modelo da página da demo
  paridade.py              compara Python e JavaScript
  paridade.js              roda a busca em JavaScript para a comparação
  gerar_transcricao.py     gera exemplos/transcricao.md
docs/
  index.html               demo estática (gerada)
  captura-chat.png         captura da interface
exemplos/
  transcricao.md           conversa de exemplo, gerada pelo programa
```

## Autor

Anderson Teixeira Soares, analista de sistemas sênior com foco em sustentação e incidentes L3 em telecom e financeiro.

- LinkedIn: https://www.linkedin.com/in/andersontsoares/
- GitHub: https://github.com/Asoares10
- Outro projeto: [analisador-de-logs](https://github.com/Asoares10/analisador-de-logs), que lê log de incidente e aponta a causa provável.

Licença MIT.
