"""Parte 1: o que o histórico do gerador diz sobre desconto e ganho."""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from . import dados as D

SQL = Path(__file__).resolve().parent.parent / "sql" / "historico.sql"
CORTES = [-np.inf, 0.0005, 0.05, 0.10, np.inf]  # (a, b]: 5% exato fica em "até 5%"
FAIXAS = ["0%", "até 5%", "5% a 10%", "10% a 15%"]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de 95% para uma proporção, que não sai de [0, 1] com poucos casos."""
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    m = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - m, c + m


def por_faixa(n: pd.DataFrame | None = None) -> pd.DataFrame:
    n = D.negocios() if n is None else n
    n = n.assign(faixa=pd.cut(n["desconto"], CORTES, labels=FAIXAS))
    t = n.groupby("faixa", observed=True).agg(
        negocios=("ganhou", "size"), ganhos=("ganhou", "sum"),
        cedido_ano_nos_ganhos=("cedido_mes", lambda s: 12 * s[n.loc[s.index, "ganhou"]].sum()))
    t["taxa_de_ganho"] = t["ganhos"] / t["negocios"]
    ic = [wilson(int(k), int(m)) for k, m in zip(t["ganhos"], t["negocios"])]
    t["ic_baixo"], t["ic_alto"] = [a for a, _ in ic], [b for _, b in ic]
    return t.reset_index()


def por_sql(b: dict | None = None) -> pd.DataFrame:
    """A mesma tabela em SQL, rodando no DuckDB sobre as tabelas do gerador."""
    b = b or D.base()
    con = duckdb.connect()
    for nome, df in b.items():
        con.register(nome, df)
    return con.execute(SQL.read_text(encoding="utf-8")).df()


def resumo(n: pd.DataFrame | None = None) -> dict:
    n = D.negocios() if n is None else n
    g = n[n["ganhou"]]
    return {"fechados": len(n), "ganhos": len(g), "taxa_de_ganho": float(n["ganhou"].mean()),
            "com_desconto_nos_ganhos": float((g["desconto"] > 0.0005).mean()),
            "cedido_ano": float(12 * g["cedido_mes"].sum()), "lista_ano": float(12 * g["lista_mes"].sum()),
            "desconto_max_item": float(D.itens()["discount"].max())}


def efeito(n: pd.DataFrame | None = None) -> dict:
    """Logística ganho ~ desconto + segmento + tipo: efeito de 10 pontos de desconto na chance, com IC."""
    n = D.negocios() if n is None else n
    m = smf.logit("ganhou ~ desconto + C(segmento) + C(type)", data=n.assign(ganhou=n["ganhou"].astype(int))
                  ).fit(disp=False)
    b, (lo, hi) = m.params["desconto"], m.conf_int().loc["desconto"]
    return {"coef": float(b), "ic": (float(lo), float(hi)), "p": float(m.pvalues["desconto"]),
            "razao_10pp": float(np.exp(0.1 * b)), "razao_10pp_ic": (float(np.exp(0.1 * lo)), float(np.exp(0.1 * hi)))}
