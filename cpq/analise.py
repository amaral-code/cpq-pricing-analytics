"""A análise da parte 2. Só usa colunas que um analista teria: nada de α, β ou do efeito do concorrente."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from . import simulacao as S

REAMOSTRAGENS = 1000
SEMENTE = 7
FOLGA = 0.01   # faixa ideal: descontos com margem esperada a até 1% da máxima


def _matriz(g: pd.DataFrame, com_concorrente: bool) -> np.ndarray:
    cols = [np.ones(len(g)), g["desconto"].to_numpy(float)]
    if com_concorrente:
        cols.append(g["concorrente"].to_numpy(float))
    return np.column_stack(cols)


def ajustar(g: pd.DataFrame, com_concorrente: bool = True) -> np.ndarray:
    """Logística ganho ~ desconto (+ concorrente). Devolve os coeficientes."""
    return sm.Logit(g["ganhou"].to_numpy(float), _matriz(g, com_concorrente)).fit(disp=False, maxiter=100).params


def curva(g: pd.DataFrame, coef: np.ndarray, com_concorrente: bool = True) -> np.ndarray:
    """Margem esperada em cada desconto da grade, com as cestas e o concorrente observados no segmento."""
    lista, custo = g["lista_mes"].to_numpy(), g["custo_mes"].to_numpy()
    c = g["concorrente"].to_numpy(float) if com_concorrente else 0.0
    out = []
    for d in S.GRADE:
        z = coef[0] + coef[1] * d + (coef[2] * c if com_concorrente else 0.0)
        out.append(np.mean(S.sigmoid(z) * 12 * (lista * (1 - d) - custo)))
    return np.array(out)


def faixa(m: np.ndarray, folga: float = FOLGA) -> tuple[float, float]:
    """Menor e maior desconto com margem a até `folga` da máxima."""
    ok = S.GRADE[m >= m.max() * (1 - folga)]
    return float(ok.min()), float(ok.max())


def por_segmento(q: pd.DataFrame, reamostragens: int = REAMOSTRAGENS, semente: int = SEMENTE) -> pd.DataFrame:
    """Coeficientes, desconto ótimo com intervalo por bootstrap, e o mesmo sem o concorrente (ingênuo)."""
    rng = np.random.default_rng(semente)
    linhas = []
    for seg in ["PME", "Médio", "Grande"]:
        g = q[q["segmento"] == seg].reset_index(drop=True)
        coef, ingenuo = ajustar(g), ajustar(g, com_concorrente=False)
        m = curva(g, coef)
        otimos = []
        for _ in range(reamostragens):
            r = g.iloc[rng.integers(0, len(g), len(g))]
            otimos.append(S.GRADE[np.argmax(curva(r, ajustar(r)))])
        lo, hi = np.percentile(otimos, [2.5, 97.5])
        f_lo, f_hi = faixa(m)
        linhas.append({"segmento": seg, "cotacoes": len(g), "taxa_de_ganho": g["ganhou"].mean(),
                       "beta": coef[1], "beta_ingenuo": ingenuo[1], "concorrente": coef[2],
                       "otimo": float(S.GRADE[np.argmax(m)]), "ic_baixo": float(lo), "ic_alto": float(hi),
                       "faixa_de": f_lo, "faixa_ate": f_hi,
                       "otimo_ingenuo": float(S.GRADE[np.argmax(curva(g, ingenuo, com_concorrente=False))])})
    return pd.DataFrame(linhas)


def politica(q: pd.DataFrame, alvo: dict[str, float | None]) -> pd.DataFrame:
    """Margem esperada verdadeira, por ano, da prática simulada contra um desconto fixo por segmento.

    Avalia com a chance verdadeira (só dá porque é simulação) para medir o que a recomendação valeria.
    Alvo None: o segmento mantém a prática atual.
    """
    anos = (q["data"].max() - q["data"].min()).days / 365.25
    linhas = []
    for seg, g in q.groupby("segmento"):
        p_atual = S.chance(g["segmento"], g["desconto"], g["concorrente"])
        atual = np.sum(p_atual * 12 * (g["lista_mes"] * (1 - g["desconto"]) - g["custo_mes"]))
        d = g["desconto"] if alvo[seg] is None else alvo[seg]
        p_alvo = S.chance(g["segmento"], d, g["concorrente"])
        novo = np.sum(p_alvo * 12 * (g["lista_mes"] * (1 - d) - g["custo_mes"]))
        linhas.append({"segmento": seg, "desconto_atual_medio": g["desconto"].mean(), "desconto_alvo": float(np.mean(d)),
                       "margem_ano_atual": atual / anos, "margem_ano_alvo": novo / anos,
                       "ganhos_ano_atual": p_atual.sum() / anos, "ganhos_ano_alvo": p_alvo.sum() / anos})
    t = pd.DataFrame(linhas)
    t["diferenca_ano"] = t["margem_ano_alvo"] - t["margem_ano_atual"]
    return t
