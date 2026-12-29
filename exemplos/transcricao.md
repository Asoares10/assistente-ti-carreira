# Conversa de exemplo

Saída real do programa em modo local (sem chave de API), gerada por `ferramentas/gerar_transcricao.py`. As respostas longas aparecem completas, como o assistente devolve.

## Como sair do N1 para o N2?

**De N1 a N3: o que muda em cada nível de suporte**

O que separa um nível do outro não é atender mais chamado, é resolver o que o nível anterior não resolve e deixar registrado o porquê.

- **N1** atende o usuário, resolve o que tem procedimento pronto e escala o resto com informação: o que quebrou, desde quando, quem é afetado, o que já foi tentado.

- **N2** investiga o sistema. Lê log, roda consulta, entende a integração, identifica se o problema é dado, configuração ou código e devolve com evidência.

- **N3** mexe na causa. Corrige código ou configuração, trata o recorrente, escreve o procedimento que o N2 vai seguir na próxima vez e conversa com desenvolvimento, fornecedor e infraestrutura.

O que faz a promoção acontecer, na prática:

- Reduzir volume no nível de cima. Quem resolve o repetitivo sobe, quem só escala continua onde está.

- Documentar. O procedimento que você escreveu é a prova de que você entendeu o problema, não só passou por ele.

- Saber o impacto no negócio. Dizer 'o faturamento de ontem não fechou' vale mais que 'o job deu erro'.

- Assumir incidente sozinho, com comunicação clara de status e prazo.

Um caminho comum em sustentação: 1 a 2 anos no N1, 2 a 3 no N2, e do N3 para especialista, coordenação ou uma área vizinha (cloud, dados, DevOps). O prazo varia com a empresa e com o quanto você documenta.

**Confirme antes de usar**

- Seu plano de carreira interno pode ter nomes e critérios diferentes dos de mercado. Vale perguntar ao gestor qual é o critério formal da empresa.

- O prazo de cada nível é referência, não regra. Empresa pequena costuma acelerar, empresa grande costuma ter etapa formal.

**Fontes**
- [Robert Half, Guia Salarial 2027, tecnologia (níveis e faixas)](https://www.roberthalf.com/br/pt/insights/guia-salarial/tecnologia)

*1 entrada(s) usada(s), cobertura da pergunta: 67%*

## Quanto ganha um analista de suporte pleno em São Paulo?

**Quanto ganha quem trabalha com suporte e infraestrutura em São Paulo**

Referência de dezembro de 2026, guia da Robert Half para São Paulo, em valores mensais: júnior de suporte tem mediana de R$ 4.700, pleno R$ 6.800, sênior R$ 8.850.

Faixas do Guia Salarial 2027 da Robert Half, páginas de cargo filtradas por São Paulo, consultadas em 28/12/2026. São valores mensais, do 25º ao 75º percentil:

- **Analista de Suporte Júnior**: R$ 3.550 / R$ 4.700 / R$ 6.000

- **Analista de Suporte Pleno**: R$ 5.150 / R$ 6.800 / R$ 8.700

- **Analista de Suporte Sênior**: R$ 6.800 / R$ 8.850 / R$ 11.350

- **Analista de Infraestrutura Júnior**: R$ 4.400 / R$ 5.750 / R$ 7.350

- **Analista de Infraestrutura Pleno**: R$ 6.400 / R$ 8.350 / R$ 10.750

- **Analista de Infraestrutura Sênior**: R$ 10.000 / R$ 13.000 / R$ 16.750

- **Especialista de Cloud**: R$ 12.500 / R$ 15.600 / R$ 20.150

- **Coordenador de Infraestrutura**: R$ 12.050 / R$ 15.600 / R$ 20.150

Como ler isso: o 25º percentil é quem está começando na função, a mediana é quem já faz o trabalho sem supervisão, o 75º é quem tem qualificação diferenciada e está pronto para o próximo passo. A distância entre mediana de suporte sênior e especialista de cloud mostra onde o mercado paga mais na virada para infraestrutura e nuvem.

O guia é média de mercado de quem a consultoria colocou. Vaga de banco e de telecom costuma pagar acima; consultoria de serviço costuma pagar abaixo com benefícios.

**Confirme antes de usar**

- O guia é referência, não oferta. Confira a faixa no anúncio da vaga e compare com Glassdoor antes de responder pretensão.

- Os valores mudam a cada edição do guia. Reconfira a data antes de usar o número numa negociação.

**Fontes**
- [Robert Half, Guia Salarial 2027, tecnologia](https://www.roberthalf.com/br/pt/insights/guia-salarial/tecnologia)
- [Robert Half, Analista de Suporte Pleno em São Paulo (tabela de cargos relacionados)](https://www.roberthalf.com/br/pt/vagas-detalhes/analista-de-suporte-pleno/sao-paulo)
- [Robert Half, Analista de Suporte Júnior em São Paulo](https://www.roberthalf.com/br/pt/vagas-detalhes/analista-de-suporte-junior/sao-paulo)

*2 entrada(s) usada(s), cobertura da pergunta: 100%*

## Como investigar uma integração que está dando timeout?

**Integração com timeout: como investigar sem chutar**

Antes de acusar o sistema externo, meça em qual etapa o tempo vai embora: sua aplicação, a rede ou o outro lado. E confira se a retentativa já duplicou o registro.

Ordem que economiza tempo de incidente:

1. **Delimite**: desde quando, atinge todos os chamados ou só alguns, e qual operação (consulta, envio, consulta de status).

2. **Meça cada etapa**: horário de início e fim da chamada no log da sua aplicação, latência de rede até o mesmo destino e, se a chamada depende de banco, o tempo da consulta.

3. **Separe os três suspeitos**: aplicação (fila, pool de conexão, thread presa), rede (DNS, firewall, proxy) e destino (o outro sistema lento, fora do ar ou respondendo devagar para todos).

4. **Compare com o histórico**: o mesmo endpoint era rápido ontem? O que mudou no horário (deploy, volume, configuração, certificado)?

5. **Leia o erro com precisão**: `Read timed out` é o destino não responder no prazo; `connect timed out` é não conseguir abrir a conexão, o que aponta para rede, firewall ou DNS; `ConnectionPoolTimeout` é o seu pool esgotado, problema seu e não do fornecedor.

6. **Confira timeout e retentativa**: valor configurado, quantas tentativas, se existe espera entre elas e se a chamada usa chave de idempotência. Retentativa sem idempotência duplica cobrança, pedido e registro.

7. **Registre a evidência**: horário, endpoint, tempo medido, código de retorno, identificador de correlação e o que o outro lado vê no mesmo horário.

O que costuma ser, na prática: destino lento com retentativa ampliando a carga, pool pequeno para o volume, consulta pesada dentro do fluxo, lote grande em uma chamada só, certificado vencido ou proxy no caminho.

Quando escalar: com número. Latência medida, taxa de erro, janela de horário e requisição de exemplo. Chamado de fornecedor com "está lento" volta com "está normal".

Depois do incidente: ajustar timeout e retentativa com idempotência, dividir lote, monitorar latência por endpoint e deixar o procedimento escrito para o próximo plantão.

**Confirme antes de usar**

- Timeout e política de retentativa são decisão do time e do fornecedor. Não mude em produção sem combinar.

- Chave de idempotência depende do contrato da API. Confira na documentação do fornecedor antes de assumir que ela existe.

Não achei nada na base sobre: dando. Se for importante, vale conferir na fonte oficial.

*1 entrada(s) usada(s), cobertura da pergunta: 75%*

## Como negociar salário na entrevista?

**Como responder pretensão salarial e negociar**

Pesquise a faixa, dê um número com margem para cima, nunca invente o salário atual e negocie o pacote, não só o fixo.

Antes da conversa, monte três números: o mínimo que você aceita, o que você considera justo e o que você pede. O pedido fica 10% a 15% acima do justo, para caber a contraproposta.

Onde pesquisar: guia da Robert Half para o cargo e a cidade, Glassdoor, e, o mais confiável, anúncios que publicam faixa. Três fontes que concordam valem mais que uma que você gostou.

Quando perguntarem 'qual sua pretensão':

- Se você tem o número pesquisado, responda a faixa: 'para esse escopo, entre X e Y, e me interessa o pacote completo'.

- Se não tem, devolva com pergunta: 'qual a faixa aprovada para a posição?'.

- Nunca infle o salário atual. Em empresa grande a verificação é comum, e perder a oferta por isso não compensa.

O que também é dinheiro: bônus, PLR, vale refeição e alimentação, plano de saúde com quem depende de você, home office, ajuda de custo, horário de plantão, folga compensatória, curso pago e certificação paga. Em suporte, o adicional de plantão e sobreaviso pode pesar mais que o fixo.

Se a oferta vier abaixo: agradeça, diga o número que fecha e o que você traz. Se não houver espaço no fixo, peça por escrito revisão em seis meses ou certificação paga.

**Confirme antes de usar**

- Benefício e bônus variam por empresa. Peça a descrição do pacote por escrito antes de comparar duas ofertas.

- O valor do guia é média; oferta acima ou abaixo não é erro, é posição da empresa no mercado.

**Fontes**
- [Robert Half, Guia Salarial 2027, tecnologia](https://www.roberthalf.com/br/pt/insights/guia-salarial/tecnologia)

*2 entrada(s) usada(s), cobertura da pergunta: 100%*

## Qual a melhor pizza de São Paulo?

Não tenho isso na base, e prefiro não improvisar.

O que eu cubro hoje inclui: De N1 a N3: o que muda em cada nível de suporte; Quanto ganha quem trabalha com suporte e infraestrutura em São Paulo; Certificações que pesam em suporte e sustentação.

Se a pergunta for sobre salário, preço de curso ou exigência de vaga, o caminho é conferir na fonte: Robert Half, Glassdoor e o anúncio da própria vaga.

*0 entrada(s) usada(s), cobertura da pergunta: 0%*
