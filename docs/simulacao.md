# Premissas da simulação de cotações

Escritas antes de rodar a análise. São hipóteses de trabalho, não fatos sobre o mercado: servem para testar se o método acha uma faixa ótima quando ela existe.

## O que é sorteado

- **6.000 cotações**, cada uma para uma conta real do gerador (sorteada com reposição), com a mistura de produtos de um negócio real do mesmo porte.
- **Concorrente na disputa:** 35% das cotações.
- **Desconto do vendedor**, por cotação, num destes níveis: 0%, 5%, 10%, 15%, 20%, 25%, 30%.

| Nível | Sem concorrente | Com concorrente |
| --- | ---: | ---: |
| 0% | 35% | 15% |
| 5% | 20% | 15% |
| 10% | 15% | 18% |
| 15% | 12% | 18% |
| 20% | 9% | 15% |
| 25% | 6% | 12% |
| 30% | 3% | 7% |

Com concorrente, o vendedor dá mais desconto. É o fator de confusão: o concorrente aumenta o desconto **e** diminui a chance de ganhar.

## Chance de ganhar

`logit P(ganho) = α[segmento] + β[segmento] × desconto − 0,8 × concorrente`

| Segmento | α | β | Ganho sem desconto e sem concorrente |
| --- | ---: | ---: | ---: |
| PME | −0,30 | 6,0 | 42,6% |
| Médio | −0,20 | 3,0 | 45,0% |
| Grande | −0,50 | 1,2 | 37,8% |

Leitura: PME é sensível a preço; Grande decide por outras coisas e desconto pesa pouco.

## Custo

Custo mensal como parte do preço de lista, por categoria do produto:

| Categoria | Custo | Margem bruta a preço cheio |
| --- | ---: | ---: |
| plataforma | 18% | 82% |
| add-on | 25% | 75% |
| serviço (Suporte Premium) | 65% | 35% |

## A verdade

A faixa ótima "verdadeira" de cada segmento sai destas premissas, calculada pelo código (`cpq.simulacao.verdade`) com a mesma grade da análise. A análise não lê α, β nem o custo do concorrente: só as colunas que um analista teria.
