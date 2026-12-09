"""Parte 2: cotações simuladas com as premissas de docs/simulacao.md, escritas antes da análise."""
import numpy as np
import pandas as pd

from . import dados as D

SEMENTE = 30
N = 6000
NIVEIS = np.array([0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30])
P_NIVEL = {False: [0.35, 0.20, 0.15, 0.12, 0.09, 0.06, 0.03],   # sem concorrente
           True: [0.15, 0.15, 0.18, 0.18, 0.15, 0.12, 0.07]}    # com concorrente: mais desconto
P_CONCORRENTE = 0.35
ALFA = {"PME": -0.30, "Médio": -0.20, "Grande": -0.50}
BETA = {"PME": 6.0, "Médio": 3.0, "Grande": 1.2}
EFEITO_CONCORRENTE = -0.8
CUSTO = {"plataforma": 0.18, "add-on": 0.25, "serviço": 0.65}   # parte do preço de lista
GRADE = np.round(np.arange(0, 0.301, 0.01), 2)
INICIO, FIM = pd.Timestamp("2025-01-01"), pd.Timestamp("2026-11-30")


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def chance(segmento, desconto, concorrente):
    """A chance verdadeira de ganhar. Só a simulação e a verdade usam esta função; a análise não."""
    a = pd.Series(segmento).map(ALFA).to_numpy()
    b = pd.Series(segmento).map(BETA).to_numpy()
    return sigmoid(a + b * np.asarray(desconto) + EFEITO_CONCORRENTE * np.asarray(concorrente, dtype=float))


def _cestas(b: dict) -> pd.DataFrame:
    """Produtos de cada negócio novo real, com lista e custo mensais, por porte da conta."""
    i = D.itens(b)
    i["custo"] = i["lista"] * i["category"].map(CUSTO)
    o = b["opportunities"][b["opportunities"]["type"] == "novo_negocio"][["opportunity_id", "account_id"]]
    o = o.merge(b["accounts"][["account_id", "company_size"]], on="account_id")
    c = i.groupby("opportunity_id").agg(lista_mes=("lista", "sum"), custo_mes=("custo", "sum"),
                                        produtos=("name", lambda s: "; ".join(sorted(s))))
    return o.merge(c.reset_index(), on="opportunity_id")[["company_size", "lista_mes", "custo_mes", "produtos"]]


def cotacoes(n: int = N, semente: int = SEMENTE, b: dict | None = None) -> pd.DataFrame:
    """Uma cotação por linha: conta real, cesta real do mesmo porte, concorrente, desconto e resultado."""
    b = b or D.base()
    rng = np.random.default_rng(semente)
    contas = b["accounts"].iloc[rng.integers(0, len(b["accounts"]), n)][["account_id", "company_size"]]
    cestas = _cestas(b)
    linhas = []
    for porte, grupo in contas.groupby("company_size", sort=True):
        opcoes = cestas[cestas["company_size"] == porte].reset_index(drop=True)
        escolha = opcoes.iloc[rng.integers(0, len(opcoes), len(grupo))].reset_index(drop=True)
        linhas.append(pd.concat([grupo.reset_index(drop=True), escolha.drop(columns="company_size")], axis=1))
    q = pd.concat(linhas, ignore_index=True)
    q = q.iloc[rng.permutation(len(q))].reset_index(drop=True)
    q["segmento"] = q["company_size"].map(D.SEGMENTO)
    q["concorrente"] = rng.random(len(q)) < P_CONCORRENTE
    q["desconto"] = [rng.choice(NIVEIS, p=P_NIVEL[bool(c)]) for c in q["concorrente"]]
    q["ganhou"] = rng.random(len(q)) < chance(q["segmento"], q["desconto"], q["concorrente"])
    dias = (FIM - INICIO).days
    q["data"] = INICIO + pd.to_timedelta(np.sort(rng.integers(0, dias + 1, len(q))), unit="D")
    q.insert(0, "quote_id", [f"QUO-{k + 1:06d}" for k in range(len(q))])
    return q[["quote_id", "data", "account_id", "company_size", "segmento", "produtos", "lista_mes", "custo_mes",
              "concorrente", "desconto", "ganhou"]]


def margem_esperada(q: pd.DataFrame, d: float, p) -> float:
    """Margem bruta esperada em 12 meses por cotação, se todas recebessem o desconto d."""
    return float(np.mean(p * 12 * (q["lista_mes"] * (1 - d) - q["custo_mes"])))


def verdade(q: pd.DataFrame) -> pd.DataFrame:
    """Curva verdadeira de margem esperada por segmento, com as cestas e o concorrente de cada cotação."""
    out = []
    for seg, g in q.groupby("segmento"):
        for d in GRADE:
            out.append({"segmento": seg, "desconto": d,
                        "margem": margem_esperada(g, d, chance(g["segmento"], d, g["concorrente"]))})
    return pd.DataFrame(out)


def otimo(curva: pd.DataFrame) -> pd.Series:
    """Desconto de maior margem esperada em cada segmento."""
    return curva.loc[curva.groupby("segmento")["margem"].idxmax()].set_index("segmento")["desconto"]
