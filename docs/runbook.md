# Runbook

## Refazer a análise

```bash
pip install -r requirements.txt
python -m cpq relatorio     # histórico e simulação: entregas/ e imagens/, cerca de 1 minuto
python -m cpq falhas        # entregas/falhas.csv, cerca de 1 minuto
pytest -q
```

O CI refaz o relatório e as falhas, e falha se o resultado mudar sem que o arquivo em `entregas/` mude junto.

## Chegaram dados reais de um teste de preço

1. Exporte as cotações do teste com: segmento, desconto sorteado, concorrente na disputa, resultado, preço de lista e custo.
2. Ponha no formato de `entregas/cotacoes_simuladas.csv` e rode `cpq.analise.por_segmento` sobre ele.
3. Só mude a faixa da PME acima de 15% se o intervalo do ótimo ficar acima de 15% **com dado observado acima de 15%**. Sem isso, é extrapolação (veja as falhas provocadas).

## Uma cotação ficou presa em "Em revisão"

O processo de aprovação manda para o usuário do diretor comercial (não há fila; desvio 4).

- Se o diretor saiu da empresa, troque o aprovador no processo `Desconto_Acima_de_15` (objeto Quote) e faça o deploy.
- Para retirar a cotação da aprovação: na cotação, *Recall Approval Request*. Ela volta a "Rascunho".

## O vendedor não consegue apresentar a cotação

A regra de validação barra "Apresentado" e "Aceito" quando o desconto máximo passa de 15% sem aprovação. Também barra quando o desconto **subiu depois** de aprovado: é preciso aprovar de novo. Isso está certo; não desligue a regra.

## O vendedor não vê o desconto máximo

Falta o conjunto de permissões `NovaTech_Cotacao`:

```bash
sf org assign permset -n NovaTech_Cotacao -b <usuario> -o novatech
```

## Mudar o limite de 15%

O limite está em 3 lugares, que precisam mudar juntos: o critério do processo de aprovação, a condição do Flow e a regra de validação. Mude os 3 no mesmo PR e rode os testes Apex (`sf apex run test -n CotacaoAprovacaoTest -o novatech`).
