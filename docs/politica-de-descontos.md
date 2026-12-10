# Recomendação de política de descontos

Para a diretoria comercial da NovaTech. Separa o que o histórico mostra do que vem da simulação; só a primeira parte é fato sobre os dados.

## 1. O que o histórico mostra

- **R$ 630,6 mil por ano** foram cedidos em desconto nos 699 negócios ganhos, 3,8% do preço de lista. 63% dos ganhos tiveram algum desconto.
- **O desconto não aumentou a chance de ganhar.** Com segmento e tipo de negócio fixos, 10 pontos a mais de desconto mudam a chance por um fator de 0,91 (IC 95%: 0,74 a 1,13). A taxa de ganho sem desconto (39,8%) e com 10% a 15% (38,4%) é a mesma dentro do erro.
- **Nenhum item passou de 15%.** A regra de aprovação nunca teria sido usada.

**Recomendação 1.** Desconto deixa de ser padrão. Nos dados, ele não comprou ganho; foi margem entregue.

## 2. O que a simulação sugere (hipótese)

Com as premissas de [`simulacao.md`](simulacao.md), a análise recuperou o desconto ótimo plantado nos três segmentos:

| Segmento | Desconto ótimo estimado | IC 95% | Faixa a até 1% da margem máxima | Verdade plantada |
| --- | ---: | ---: | ---: | ---: |
| PME | 23% | 22% a 24% | 20% a 27% | 23% |
| Médio | 16% | 8% a 21% | 11% a 22% | 13% |
| Grande | 15% | 0% a 30% | 8% a 21% | 0% |

**Recomendação 2, por segmento** (revista em 10/12/2026, depois das falhas provocadas):

| Segmento | Faixa | Aprovação |
| --- | --- | --- |
| PME | até 15% hoje; **20% a 25% só depois do teste de preço** (seção 4) | acima de 15%, como hoje, até o teste responder |
| Médio | 10% a 15% | acima de 15%, como hoje |
| Grande | até 5% | acima de 15%, como hoje; e um teste controlado antes de mudar |

**Por que a PME não vai direto para 20% a 25%.** O histórico real não tem nenhum desconto acima de 15%. Qualquer número acima disso é extrapolação da forma da curva, e o dado não diz qual é a forma. Nas [falhas provocadas](../entregas/falhas.csv), com o histórico só até 15% e um efeito que para de crescer em 15%, a análise recomenda 23% com intervalo de 21% a 24%, estreito e errado. O ótimo verdadeiro é 15%, e seguir a análise perde 12,8% da margem esperada da PME.

Grande tem 384 cotações: o intervalo cobre a grade inteira, e o dado não decide. A faixa de até 5% é prudência, não resultado.

**O valor, se as premissas valessem:** R$ 1,23 milhão por ano a mais de margem bruta esperada (+4,9%), quase tudo da PME. Com o teto único de 15% para todos, R$ 947 mil. **O teto único deixa R$ 285 mil por ano na mesa**, porque o desconto que mais dá margem na PME passa de 15%.

## 3. Por que registrar o concorrente

Sem saber se havia concorrente, a mesma análise recomenda **1% no Médio** em vez de 16%. O concorrente aumenta o desconto e diminui a chance de ganhar; olhando só desconto e resultado, o desconto parece não funcionar.

**Recomendação 3.** Campo obrigatório "Concorrente na disputa" na oportunidade antes da cotação. Sem ele, nenhuma análise de desconto do histórico real é confiável.

## 4. Antes de mudar a política de verdade

Os números da parte 2 vêm de premissas. Para medir a resposta real ao desconto: sortear a faixa de desconto (15%, 20% ou 25%) em uma parte das cotações PME por um trimestre (um teste de preço) e repetir esta análise com o resultado. O sorteio resolve as duas falhas que a análise não consegue resolver sozinha: a falta de dado acima de 15% e o concorrente que puxa o desconto.
