# Decisões do projeto 30

Escritas antes da análise. O que desviar fica registrado no fim.

## A pergunta

Quanto desconto a NovaTech dá, o que ele compra em taxa de ganho, o que custa em margem, e qual a faixa de desconto que dá mais margem esperada em cada segmento.

## O que os dados do gerador permitem (medido antes de decidir)

Nos 1.800 negócios fechados do [gerador](https://github.com/amaral-code/novatech-data-generator) (v1.1.1):

| Desconto médio do negócio | Taxa de ganho | Negócios |
| --- | ---: | ---: |
| 0% | 39,8% | 644 |
| até 5% | 41,3% | 397 |
| 5% a 10% | 36,3% | 600 |
| 10% a 15% | 34,5% | 55 |

Três limites:

1. **O desconto é sorteado depois de o resultado estar decidido** (`novatech/opportunities.py`): no gerador, desconto não muda a chance de ganhar. Qualquer "efeito" no histórico é ruído.
2. **Nenhum item passa de 15%.** A regra de aprovação acima de 15% nunca dispararia no histórico.
3. **Não há custo.** Sem custo, não há margem.

## D1. Duas partes, separadas

**Parte 1, histórico.** Mede o que dá para medir com honestidade: quanto foi cedido em desconto nos negócios ganhos e se a taxa de ganho sobe com o desconto. Em SQL (DuckDB sobre o gerador) e em Python, com intervalo de confiança. A conclusão esperada é "o desconto não comprou ganho", e isso vale como achado sobre os dados, não sobre o mundo.

**Parte 2, simulação de cotações.** Um processo de cotação simulado neste repositório, com premissas escritas antes da análise em [`simulacao.md`](simulacao.md): resposta da chance de ganho ao desconto por segmento, custo por categoria de produto e um fator de confusão (concorrente na disputa). A análise só vê o que um analista veria (desconto, segmento, concorrente, resultado, preço e custo) e precisa **recuperar** a faixa ótima plantada. Se não recuperar, o método está errado, e isso entra no README.

O gerador (projeto 01) não muda: os outros 20 projetos continuam batendo.

## D2. Segmentos

Pelo porte da conta: **PME** (1-10 e 11-50), **Médio** (51-200 e 201-1000) e **Grande** (1000+).

## D3. Métrica de decisão

Margem bruta esperada por cotação, em 12 meses: `P(ganho | desconto) × 12 × (preço de lista × (1 − desconto) − custo)`. Taxa de ganho sozinha leva a dar desconto demais; receita sozinha ignora que o Suporte Premium tem custo alto.

## D4. Como achar a faixa ótima

1. Regressão logística por segmento: `ganho ~ desconto + concorrente`, ajustada nas cotações simuladas.
2. Margem esperada numa grade de 0% a 30%, de 1 em 1 ponto, com a mistura de produtos e custos do próprio segmento.
3. Intervalo do desconto ótimo por bootstrap (1.000 reamostragens).
4. **Critério de acerto:** a verdade plantada cai dentro do intervalo nos 3 segmentos.
5. **Comparação obrigatória:** a mesma regressão **sem** o concorrente, para mostrar o viés de quem olha só desconto e resultado.

## D5. Salesforce

| Peça | Regra |
| --- | --- |
| Cotações (Quotes) | ativadas na org; a tabela de preço padrão com os 8 produtos da NovaTech |
| `Desconto_Maximo__c` na cotação | o maior desconto entre os itens (resumo do item da cotação) |
| Processo de aprovação | cotação com desconto máximo **acima de 15%** vai para o diretor comercial |
| Flow | envia sozinho para aprovação quando a cotação passa de 15% |
| Regra de validação | cotação acima de 15% não vira "Apresentada" nem "Aceita" sem aprovação |

## Alternativas consideradas

Acrescentado na revisão de 10/12/2026. As escolhas não mudaram; o que faltava era o registro do que foi descartado e do que cada escolha custa.

| Decisão | Escolhida | Descartada | Por quê | Custo da escolha |
| --- | --- | --- | --- | --- |
| Como responder sobre margem | simulação com premissas escritas antes | mudar o gerador para o desconto ter efeito; só o histórico | mudar o gerador quebraria os outros 20 projetos; o histórico não tem custo nem desconto acima de 15% | a resposta vale o que valem as premissas: ver as falhas provocadas (desvio 6) |
| Modelo da chance de ganhar | logística com desconto em reta | curva flexível (spline, GAM); árvore | 3 parâmetros por segmento e intervalo por bootstrap, explicáveis a quem aprova a política | a forma é imposta: fora do intervalo observado, o modelo extrapola a reta |
| Métrica | margem bruta esperada em 12 meses | taxa de ganho; receita | taxa de ganho leva a dar desconto demais; receita ignora o custo do Suporte Premium | precisa de custo por produto, que é premissa (35% a 82% de margem) |
| Incerteza | bootstrap do ótimo | intervalo dos coeficientes | o que se decide é o desconto, e não o β | 1.000 ajustes por segmento: o relatório leva cerca de 1 minuto |
| Aprovação na org | processo de aprovação + Flow + regra de validação | Salesforce CPQ (pacote pago); só regra de validação | a org Developer Edition não tem CPQ; só a regra barraria sem encaminhar | o aprovador é um usuário, sem fila (desvio 4) |

## Critérios de acerto

1. Histórico: reais cedidos e taxa de ganho por faixa, iguais em SQL e em Python.
2. Simulação: a faixa ótima plantada dentro do intervalo de bootstrap nos 3 segmentos.
3. Org: uma cotação acima de 15% entra em aprovação sozinha e não pode ser apresentada antes de aprovada; uma de 15% ou menos não entra.

## Desvios, depois de rodar

1. **A tabela medida antes de decidir tinha as fronteiras erradas.** No cálculo rápido, o negócio com exatamente 5% caiu em "5% a 10%" por arredondamento de ponto flutuante, e 104 negócios com 15% exatos ficaram de fora (397, 600 e 55; soma 1.696). Com o desconto arredondado, o certo é 596, 401 e 159, somando os 1.800. A conclusão não muda: nenhuma faixa ganha mais que a sem desconto. Um teste cobre o caso.
2. **Critérios 1 e 2 cumpridos.** SQL e Python iguais; a verdade plantada dentro do intervalo nos 3 segmentos. Mas no Grande o intervalo vai de 0% a 30%: o critério passa sem informar nada, e a recomendação não usa o ótimo estimado de 15%.
3. **Critério 3 cumprido com um caso a mais.** Cotação já apresentada não aceita subir o desconto além do aprovado: a regra de validação dispara no recálculo do resumo e barra o próprio item.
4. **Fila de aprovação não deu.** A fila do diretor comercial exige um objeto que a cotação não aceita; o aprovador é o usuário do diretor, e o processo fica preso a esta org.
5. **A org aplica permissão de campo até nas consultas de teste.** O teste Apex atribui o conjunto `NovaTech_Cotacao` a quem roda.
6. **Falhas provocadas mudaram a recomendação da PME (revisão de 10/12/2026).** A simulação usa a mesma forma de curva que a análise, então o critério 2 testava o caso fácil. `cpq/falhas.py` muda a verdade em 6 cenários, com 300 reamostragens cada. 5 dos 21 intervalos erraram a verdade. O pior caso é o que mais parece o real: histórico até 15% e um efeito que satura em 15%. Nele a análise manda 23% para a PME, com intervalo de 21% a 24%, e perde 12,8% da margem. A recomendação de 20% a 25% para a PME passou a depender do teste de preço.
