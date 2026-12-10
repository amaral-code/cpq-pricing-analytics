# Cotação, desconto e margem: CPQ no Salesforce + análise de preço · NovaTech

[![CI](https://github.com/amaral-code/cpq-pricing-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/cpq-pricing-analytics/actions/workflows/ci.yml)

[English below](#english)

Um processo de cotação no Salesforce (produtos, tabelas de preço, cotações e aprovação de desconto acima de 15%) e a análise que responde: quanto desconto a NovaTech dá, o que ele compra em taxa de ganho, o que custa em margem e qual a faixa ideal por segmento. Os dados vêm do [gerador](https://github.com/amaral-code/novatech-data-generator) (projeto 01) e a org é a do [CRM](https://github.com/amaral-code/crm-sales-cloud-b2b) (projeto 02); a NovaTech é fictícia. É o projeto 30 da série.

## Problema

O vendedor dá desconto sem regra e sem saber se ele ajuda a fechar. Ninguém aprova desconto alto, e ninguém sabe quanto de margem sai por ano.

## Solução

| Parte | O que foi feito |
| --- | --- |
| Salesforce | cotações ativadas; 2 tabelas de preço com os 8 produtos; `Desconto_Maximo__c` (maior desconto entre os itens); **processo de aprovação acima de 15%** para o diretor comercial; Flow que envia sozinho; regra que barra apresentar sem aprovação |
| Histórico | 1.800 negócios fechados, em [SQL](sql/historico.sql) (DuckDB) e Python, com intervalo de confiança e regressão logística |
| Simulação | 6.000 cotações em contas e cestas reais, com [premissas escritas antes da análise](docs/simulacao.md); a análise precisa recuperar a faixa ótima plantada |
| Recomendação | [política de descontos](docs/politica-de-descontos.md) por segmento |

As decisões e os critérios de acerto estão em [`docs/decisoes.md`](docs/decisoes.md).

## Resultado

### 1. Histórico: o desconto não comprou ganho

| Desconto médio do negócio | Negócios | Taxa de ganho | IC 95% | Cedido por ano nos ganhos |
| --- | ---: | ---: | ---: | ---: |
| 0% | 644 | 39,8% | 36,0% a 43,6% | R$ 0 |
| até 5% | 596 | 40,6% | 36,7% a 44,6% | R$ 203 mil |
| 5% a 10% | 401 | 34,9% | 30,4% a 39,7% | R$ 258 mil |
| 10% a 15% | 159 | 38,4% | 31,2% a 46,1% | R$ 170 mil |

- **R$ 630,6 mil por ano** cedidos em 63% dos 699 negócios ganhos (3,8% do preço de lista).
- Com segmento e tipo fixos, 10 pontos a mais de desconto mudam a chance de ganhar por um fator de **0,91 (IC 0,74 a 1,13)**: sem efeito.
- SQL e Python dão a mesma tabela, conferido em teste.

![Histórico](imagens/1-historico.png)

**Por que não tem efeito:** no gerador, o desconto é sorteado depois de o resultado estar decidido. Nenhum item passa de 15% e não há custo. O histórico não responde a pergunta de margem; daí a parte 2.

### 2. Simulação: a análise recupera a faixa ótima

| Segmento | Cotações | Ótimo estimado | IC 95% (bootstrap) | Verdade plantada |
| --- | ---: | ---: | ---: | ---: |
| PME | 2.709 | **23%** | 22% a 24% | 23% |
| Médio | 2.907 | **16%** | 8% a 21% | 13% |
| Grande | 384 | 15% | 0% a 30% | 0% |

A verdade cai dentro do intervalo nos 3 segmentos. No Grande, o intervalo cobre a grade inteira: com 384 cotações o dado não decide, e o README diz isso em vez de recomendar 15%.

![Margem por desconto](imagens/2-margem-por-desconto.png)

**Correlação não é causa.** Com concorrente na disputa, o vendedor dá mais desconto e ganha menos. Sem essa variável, a mesma análise subestima o efeito do desconto em todos os segmentos e recomenda **1% no Médio** em vez de 16%.

![Viés do concorrente](imagens/3-vies-do-concorrente.png)

**Quanto vale (se as premissas valessem):** a política por segmento dá **R$ 1,23 milhão por ano** a mais de margem bruta esperada (+4,9%). O teto único de 15% dá R$ 947 mil: **deixa R$ 285 mil por ano na mesa**, porque o ótimo da PME passa de 15%.

### 3. Salesforce

| Medida, na org (Developer Edition) | Valor |
| --- | ---: |
| Testes Apex do processo de cotação | 4 de 4 |
| Cotações das oportunidades em aberto | 94, com 175 itens |
| Desconto nessas cotações | R$ 71 mil/ano sobre R$ 2,36 mi de lista (3,0%) |
| Cotações que foram para aprovação | 0 (nenhuma passa de 15%, como no histórico) |

Os testes provam na org: até 15%, a cotação é apresentada direto; acima de 15%, o Flow envia sozinha e o status vira "Em revisão"; sem aprovação, "Apresentado" é barrado; aprovada a 20%, subir para 25% barra de novo; rejeitada, fica rejeitada.

## Recomendação

Resumo de [`docs/politica-de-descontos.md`](docs/politica-de-descontos.md):

1. **Desconto deixa de ser padrão:** no histórico, ele não comprou ganho.
2. **Faixa por segmento** (da simulação): Médio de 10% a 15%; Grande até 5%. Na PME, a simulação aponta de 20% a 25%, mas **só depois de um teste de preço**: o histórico real não passa de 15%, e as falhas provocadas mostram que a análise erra com confiança ao extrapolar.
3. **"Concorrente na disputa" obrigatório** na oportunidade: sem ele, qualquer análise do histórico real sai enviesada.
4. **Teste de preço** num trimestre de cotações PME antes de mudar a política de verdade.

## Falhas provocadas

A simulação usa a mesma forma de curva (logística, reta no desconto) que a análise ajusta. Ela testa o método no caso mais fácil. [`cpq/falhas.py`](cpq/falhas.py) muda o mundo sem avisar a análise ([`entregas/falhas.csv`](entregas/falhas.csv), 300 reamostragens por cenário):

| Cenário | Intervalos que erram a verdade | Pior perda de margem |
| --- | ---: | ---: |
| premissas do protocolo (resultado sorteado de novo) | 0 de 3 | 0% |
| o efeito do desconto para de crescer em 15% | 1 de 3 | 4,8% |
| o desconto só pesa acima de 10% | 2 de 3 | 5,4% |
| um quarto das cotações | 1 de 3 | 0,4% |
| histórico só até 15%, como o real | 0 de 3 | 0,3% |
| metade dos concorrentes sem registro | 0 de 3 | 0,9% (o Médio cai de 13% para 6%) |
| **histórico só até 15% e efeito que satura em 15%** | **1 de 3** | **12,8%** |

**O achado:** na última linha, a análise recomenda **23% para a PME, com intervalo de 21% a 24%**. O ótimo verdadeiro é 15%. Com o histórico parando em 15%, a curva reta e a curva que satura descrevem os dados igualmente bem; só divergem onde não há dado. Por isso a recomendação para a PME agora depende de um teste de preço, e um teste no CI segura esse resultado.

## Limites

- **A parte 2 vale o que valem as premissas.** Com a forma da curva errada, o intervalo de confiança fica estreito e errado: 5 dos 21 intervalos nas falhas provocadas não cobrem a verdade.
- **O histórico não tem desconto acima de 15% nem custo.** Ele não responde sobre margem, e qualquer recomendação acima de 15% é extrapolação.
- **O segmento Grande tem 384 cotações.** O dado não decide, e a recomendação de até 5% é prudência.
- **A regra de aprovação não foi exercitada com dado real:** nenhuma das 94 cotações passa de 15%. Os testes Apex provam a regra com cotações criadas no teste.
- **O aprovador é o usuário do diretor nesta org.** Não há fila (desvio 4).

O que fazer com a política e com o processo na org está no [runbook](docs/runbook.md).

## Como rodar

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # Linux/macOS: .venv/bin/pip
python -m cpq relatorio        # histórico + simulação: entregas/ e imagens/
pytest -q                      # 11 testes
sf project deploy start --manifest manifest/package.xml --target-org novatech \
  --test-level RunSpecifiedTests --tests CotacaoAprovacaoTest
sf apex run -f scripts/apex/tabelas_de_preco.apex -o novatech
python -m cpq crm novatech     # cotações das oportunidades em aberto (idempotente)
```

O aprovador no processo de aprovação é o usuário do diretor comercial da org do projeto 02; em outra org, troque o nome de usuário no arquivo do processo.

## Tecnologias

Salesforce (Products, Price Books, Quotes, Approval Process, Flow, Apex) · Python · pandas · statsmodels · DuckDB (SQL) · matplotlib · pytest · GitHub Actions

---

<a id="english"></a>

# Quotes, discounts and margin: Salesforce CPQ + pricing analysis · NovaTech

A quoting process in Salesforce (products, price books, quotes and approval for discounts above 15%) and the analysis behind it: how much discount NovaTech gives, what it buys in win rate, what it costs in margin, and the best discount band per segment. Data from the [generator](https://github.com/amaral-code/novatech-data-generator) (project 01); same org as the [CRM](https://github.com/amaral-code/crm-sales-cloud-b2b) (project 02). NovaTech is fictional. Project 30 of the series.

## Result

**History (fact about the data):** R$ 630.6k per year given away in 63% of 699 won deals (3.8% of list price). Holding segment and deal type, 10 more points of discount change the odds of winning by **0.91 (CI 0.74 to 1.13)**: no effect. In the generator, discount is drawn after the outcome, never above 15%, and there is no cost, so history cannot answer the margin question.

**Simulation (hypothesis):** 6,000 quotes on real accounts and product mixes, with assumptions written before the analysis. The analysis recovers the planted optimum: SMB **23%** (CI 22 to 24%, truth 23%), Mid-market **16%** (CI 8 to 21%, truth 13%); Enterprise is inconclusive with 384 quotes (CI 0 to 30%). Ignoring the competitor variable biases the discount effect down and recommends **1%** for Mid-market instead of 16%. A segment policy would add **R$ 1.23M per year** in expected gross margin (+4.9%); a flat 15% cap leaves R$ 285k per year on the table.

**Salesforce:** 4 of 4 Apex tests prove the process in the org (auto-submit above 15%, "Presented" blocked without approval, re-blocked if the discount rises after approval). 94 quotes for the open opportunities, 175 lines, R$ 71k/year in discount, 0 sent to approval.

## Provoked failures and limits

The simulation uses the same curve shape the analysis fits, so it tests the method in the easiest case. [`cpq/falhas.py`](cpq/falhas.py) changes the true response without telling the analysis.

- **The worst case matches the real history.** No discount above 15% has been observed, and the true effect stops growing at 15%. The analysis then recommends **23% for SMB, with a tight CI from 21% to 24%**, while the true optimum is 15%. Following it loses **12.8%** of the segment's expected margin.
- **Overall, 5 of the 21 intervals miss the truth** when the curve shape is wrong or the data is small.

The SMB recommendation above 15% therefore now waits for a randomized price test. That result is pinned by a test in CI.

Other limits:
- Enterprise is inconclusive with 384 quotes.
- The approval rule has not been exercised on real quotes, because none of the 94 goes above 15%.

See the [runbook](docs/runbook.md).

## Tech

Salesforce (Products, Price Books, Quotes, Approval Process, Flow, Apex) · Python · pandas · statsmodels · DuckDB · matplotlib · pytest · GitHub Actions
