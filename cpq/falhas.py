"""Falhas provocadas: a análise fica igual, e o mundo deixa de ser como ela supõe.

A simulação de docs/simulacao.md usa a mesma forma (logística, reta no desconto) que a análise ajusta,
então ela testa o método no caso mais fácil. Aqui a verdade muda e a análise não sabe disso.
Para cada cenário e segmento: o ótimo estimado, o intervalo, o ótimo verdadeiro e quanto da margem
esperada máxima se perde seguindo o ótimo estimado.

python -m cpq falhas   ->  entregas/falhas.csv
"""
import numpy as np
import pandas as pd

from . import analise as A
from . import simulacao as S

REAMOSTRAGENS = 300  # menos que as 1.000 da análise principal: são 6 cenários
SEMENTE = 31


def _logit(seg, d, conc, forma: str):
    a = pd.Series(seg).map(S.ALFA).to_numpy()
    b = pd.Series(seg).map(S.BETA).to_numpy()
    d = np.asarray(d, dtype=float)
    if forma == "satura":  # o desconto ajuda até 15% e depois não muda mais nada
        efeito = b * np.minimum(d, 0.15)
    elif forma == "degrau":  # só desconto acima de 10% muda a decisão, e muda com o dobro da força
        efeito = 2 * b * np.maximum(d - 0.10, 0)
    else:
        efeito = b * d
    return a + efeito + S.EFEITO_CONCORRENTE * np.asarray(conc, dtype=float)


def _chance(seg, d, conc, forma):
    return S.sigmoid(_logit(seg, d, conc, forma))


def _verdade(q: pd.DataFrame, forma: str) -> pd.DataFrame:
    linhas = []
    for seg, g in q.groupby("segmento"):
        for d in S.GRADE:
            p = _chance(g["segmento"], d, g["concorrente_real"], forma)
            linhas.append({"segmento": seg, "desconto": d, "margem": S.margem_esperada(g, d, p)})
    return pd.DataFrame(linhas)


def cenario(nome: str, forma: str = "reta", n: int = S.N, teto_observado: float | None = None,
            perde_concorrente: float = 0.0) -> pd.DataFrame:
    rng = np.random.default_rng(SEMENTE)
    q = S.cotacoes(n=n)
    q["concorrente_real"] = q["concorrente"]
    if teto_observado is not None:  # como no histórico real: ninguém deu mais que o teto
        niveis = S.NIVEIS[S.NIVEIS <= teto_observado + 1e-9]
        prob = {c: np.array(S.P_NIVEL[c][: len(niveis)]) / sum(S.P_NIVEL[c][: len(niveis)]) for c in (False, True)}
        q["desconto"] = [rng.choice(niveis, p=prob[bool(c)]) for c in q["concorrente_real"]]
    q["ganhou"] = rng.random(len(q)) < _chance(q["segmento"], q["desconto"], q["concorrente_real"], forma)
    if perde_concorrente:  # o vendedor deixa o campo em branco: o analista vê "sem concorrente"
        q["concorrente"] = q["concorrente_real"] & (rng.random(len(q)) >= perde_concorrente)
    r = A.por_segmento(q, reamostragens=REAMOSTRAGENS).set_index("segmento")
    v = _verdade(q, forma)
    linhas = []
    for seg in ["PME", "Médio", "Grande"]:
        curva = v[v.segmento == seg].set_index("desconto").margem
        d_verdade = float(curva.idxmax())
        d_est = float(r.loc[seg, "otimo"])
        linhas.append({"cenario": nome, "segmento": seg, "cotacoes": int(r.loc[seg, "cotacoes"]),
                       "otimo_estimado": d_est, "ic_baixo": float(r.loc[seg, "ic_baixo"]), "ic_alto": float(r.loc[seg, "ic_alto"]),
                       "otimo_verdadeiro": d_verdade,
                       "verdade_no_ic": bool(r.loc[seg, "ic_baixo"] <= d_verdade <= r.loc[seg, "ic_alto"]),
                       "margem_perdida_pct": round(100 * (1 - curva.loc[d_est] / curva.max()), 2)})
    return pd.DataFrame(linhas)


CENARIOS = {
    "premissas do protocolo": {},
    "efeito satura em 15%": {"forma": "satura"},
    "efeito só acima de 10%": {"forma": "degrau"},
    "um quarto das cotações": {"n": S.N // 4},
    "histórico só até 15%": {"teto_observado": 0.15},
    "metade dos concorrentes sem registro": {"perde_concorrente": 0.5},
    "histórico só até 15% e efeito satura em 15%": {"teto_observado": 0.15, "forma": "satura"},
}


def todos() -> pd.DataFrame:
    return pd.concat([cenario(nome, **kw) for nome, kw in CENARIOS.items()], ignore_index=True)
