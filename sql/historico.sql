-- Desconto cedido e taxa de ganho por faixa, nos negócios fechados do gerador.
-- Tabelas: opportunities, opportunity_line_items, products, accounts (as do gerador, com os mesmos nomes).
WITH itens AS (
    SELECT li.opportunity_id,
           SUM(p.monthly_price)                    AS lista_mes,
           SUM(li.monthly_price)                   AS pago_mes,
           SUM(p.monthly_price - li.monthly_price) AS cedido_mes
    FROM opportunity_line_items li
    JOIN products p USING (product_id)
    GROUP BY li.opportunity_id
),
fechados AS (
    SELECT o.opportunity_id,
           o.stage = 'Fechada Ganha'          AS ganhou,
           ROUND(1 - i.pago_mes / i.lista_mes, 6) AS desconto,  -- arredonda: 5% exato não pode cair em 5% a 10%
           i.lista_mes, i.cedido_mes
    FROM opportunities o
    JOIN itens i USING (opportunity_id)
    WHERE o.stage IN ('Fechada Ganha', 'Fechada Perdida')
)
SELECT CASE WHEN desconto < 0.0005 THEN '0%'
            WHEN desconto <= 0.05 THEN 'até 5%'
            WHEN desconto <= 0.10 THEN '5% a 10%'
            ELSE '10% a 15%' END                                     AS faixa,
       COUNT(*)                                                       AS negocios,
       SUM(CASE WHEN ganhou THEN 1 ELSE 0 END)                        AS ganhos,
       ROUND(AVG(CASE WHEN ganhou THEN 1.0 ELSE 0.0 END), 4)          AS taxa_de_ganho,
       ROUND(SUM(CASE WHEN ganhou THEN 12 * cedido_mes ELSE 0 END), 2) AS cedido_ano_nos_ganhos
FROM fechados
GROUP BY 1
ORDER BY MIN(desconto);
