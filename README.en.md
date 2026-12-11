# Quotes, discounts and margin: Salesforce CPQ + pricing analysis · NovaTech

[![CI](https://github.com/amaral-code/cpq-pricing-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/cpq-pricing-analytics/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/amaral-code/cpq-pricing-analytics)](https://github.com/amaral-code/cpq-pricing-analytics/releases)

[Português](README.md)

## Explain it in 1 minute

1. **Problem:** reps give discounts without rules, nobody approves large ones, and nobody knows whether discounts help close deals or only cost margin.
2. **Decision:**
   - History answers what happened.
   - A simulation with assumptions written first answers the margin question.
   - In the org, approval above 15% works without paid CPQ.
3. **Engineering:**
   - SQL and Python produce the same table, checked in a test.
   - The model is a logistic regression with bootstrap intervals.
   - The org has a Flow, an approval process, a validation rule and 4 Apex tests.
   - CI rebuilds every deliverable from scratch.
4. **Proof:**
   - R$ 630.6k per year is given away with no effect on winning.
   - The analysis recovers the planted optimum.
   - The org holds 94 real quotes.
5. **What went wrong:**
   - The real history stops at 15%. When the effect saturates there, the analysis confidently recommends 23% for SMB. The true optimum is 15%, so following it loses 12.8% of margin.
   - SMB above 15% now waits for a price test.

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

## License

MIT
