# Cotação, desconto e margem: CPQ no Salesforce + análise de preço · NovaTech

[![CI](https://github.com/amaral-code/cpq-pricing-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/cpq-pricing-analytics/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/amaral-code/cpq-pricing-analytics)](https://github.com/amaral-code/cpq-pricing-analytics/releases)

[English](README.en.md)

Um processo de cotação no Salesforce (produtos, tabelas de preço, cotações e aprovação de desconto acima de 15%) e a análise que responde: quanto desconto a NovaTech dá, o que ele compra em taxa de ganho, o que custa em margem e qual a faixa ideal por segmento. Os dados vêm do [gerador](https://github.com/amaral-code/novatech-data-generator) (projeto 01) e a org é a do [CRM](https://github.com/amaral-code/crm-sales-cloud-b2b) (projeto 02); a NovaTech é fictícia. É o projeto 30 da série.

## Como explicar em 1 minuto

1. **Problema:** o vendedor dá desconto sem regra, ninguém aprova desconto alto, e ninguém sabe se o desconto ajuda a fechar ou só tira margem.
2. **Decisão:** duas partes separadas. O histórico responde o que aconteceu; uma simulação com premissas escritas antes responde sobre margem, que o histórico não tem. Na org, aprovação acima de 15% sem o CPQ pago. Alternativas e custo em [docs/decisoes.md](docs/decisoes.md).
3. **Engenharia:** SQL (DuckDB) e Python com a mesma tabela, conferido em teste; regressão logística com intervalo por bootstrap; Flow, processo de aprovação, regra de validação e 4 testes Apex na org; o CI refaz as entregas do zero e exige que saiam iguais.
4. **Prova:** R$ 630,6 mil por ano cedidos sem efeito no ganho (fator 0,91, IC 0,74 a 1,13); a análise recupera o ótimo plantado (PME 23%, verdade 23%); 94 cotações reais na org.
5. **O que deu errado:** com o histórico parando em 15% e um efeito que satura, a análise manda 23% para a PME com um intervalo estreito, e o ótimo é 15%: perde 12,8% da margem. Por isso a PME acima de 15% depende de um teste de preço.

## Onde ele entra

```mermaid
flowchart LR
    G["01 gerador<br/>1.800 negócios fechados"] --> H["histórico<br/>SQL e Python"]
    G --> S["simulação<br/>6.000 cotações"]
    H --> P["política de descontos"]
    S --> P
    P --> O["org do 02<br/>cotação, Flow e aprovação"]
    O --> C["94 cotações<br/>das oportunidades abertas"]
```

## O que rodou e onde

| Peça | Ferramenta | Onde roda | Por quê |
| --- | --- | --- | --- |
| Histórico | DuckDB (SQL) e pandas | local e CI | a mesma tabela por dois caminhos |
| Modelo | statsmodels, logística e bootstrap de 1.000 | local e CI | 3 parâmetros por segmento, explicáveis |
| Simulação | Python, com premissas em [docs/simulacao.md](docs/simulacao.md) | local e CI | o histórico não tem custo nem desconto acima de 15% |
| Processo | Quotes, Price Books, Approval Process, Flow e Apex | org Developer Edition do projeto 02 | o CPQ pago não existe nessa org |
| Carga | `python -m cpq crm` | contra a org | idempotente |
| CI/CD | GitHub Actions | ruff, testes, entregas iguais, metadados convertidos e deploy de teste | |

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

## Falhas e achados

| O que aconteceu | Como apareceu | O que mudou |
| --- | --- | --- |
| O desconto não comprou ganho no histórico | regressão com segmento e tipo fixos | o histórico não responde sobre margem; entrou a simulação |
| Sem a variável do concorrente, o Médio sai com 1% em vez de 16% | análise sem a variável | "concorrente na disputa" obrigatório na oportunidade |
| Histórico até 15% e efeito que satura: PME 23% com IC 21% a 24%, verdade 15% | falhas provocadas; teste commitado antes do conserto da recomendação ([`5a090f7`](https://github.com/amaral-code/cpq-pricing-analytics/commit/5a090f7)) | PME acima de 15% só depois de teste de preço |
| O resumo dava números diferentes no Linux e no Windows | CI | 6 casas decimais |
| Nenhuma das 94 cotações reais passa de 15% | carga na org | a regra é provada só pelos testes Apex |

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
pytest -q                      # 12 testes
sf project deploy start --manifest manifest/package.xml --target-org novatech \
  --test-level RunSpecifiedTests --tests CotacaoAprovacaoTest
sf apex run -f scripts/apex/tabelas_de_preco.apex -o novatech
python -m cpq crm novatech     # cotações das oportunidades em aberto (idempotente)
```

O aprovador no processo de aprovação é o usuário do diretor comercial da org do projeto 02; em outra org, troque o nome de usuário no arquivo do processo.

## CI/CD

| Workflow | Quando | O que faz |
| --- | --- | --- |
| CI | push e pull request | ruff, 12 testes, histórico, simulação e falhas refeitos do zero e iguais aos commitados, metadados convertidos |
| Deploy na org | push que mexe em metadado; manual | deploy de teste com os 4 testes Apex; implantar é manual (precisa do secret `SF_AUTH_URL`) |
| release | tag `v*` | refaz tudo e publica entregas, imagens, metadados (source e mdapi), SQL e docs |
| Dependabot | todo mês | actions e pip |

## Tecnologias

Salesforce (Products, Price Books, Quotes, Approval Process, Flow, Apex) · Python · pandas · statsmodels · DuckDB (SQL) · matplotlib · pytest · GitHub Actions

## Licença

MIT
