"""Os 3 gráficos do README."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import analise as A  # noqa: E402
from . import simulacao as S  # noqa: E402

COR = {"PME": "#2a6fdb", "Médio": "#e07b39", "Grande": "#4a9d5b"}


def _salvar(fig, caminho: Path):
    fig.tight_layout()
    fig.savefig(caminho, dpi=130)
    plt.close(fig)


def historico(t: pd.DataFrame, caminho: Path):
    fig, ax = plt.subplots(figsize=(7, 4))
    x = np.arange(len(t))
    ax.errorbar(x, t["taxa_de_ganho"] * 100, yerr=[(t["taxa_de_ganho"] - t["ic_baixo"]) * 100,
                (t["ic_alto"] - t["taxa_de_ganho"]) * 100], fmt="o", capsize=5, color="#2a6fdb")
    for i, n in enumerate(t["negocios"]):
        ax.annotate(f"{n} negócios", (i, t["ic_baixo"].iloc[i] * 100 - 3.5), ha="center", fontsize=8)
    ax.set_xticks(x, t["faixa"])
    ax.set_ylabel("Taxa de ganho (%)")
    ax.set_xlabel("Desconto médio do negócio")
    ax.set_title("Histórico: mais desconto não trouxe mais ganho (IC 95%)")
    ax.set_ylim(20, 55)
    _salvar(fig, caminho)


def curvas(q: pd.DataFrame, r: pd.DataFrame, caminho: Path):
    v = S.verdade(q)
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, seg in zip(axs, ["PME", "Médio", "Grande"]):
        g = q[q["segmento"] == seg]
        m = A.curva(g, A.ajustar(g)) / 1000
        verd = v[v["segmento"] == seg]
        linha = r.set_index("segmento").loc[seg]
        ax.axvspan(linha["ic_baixo"] * 100, linha["ic_alto"] * 100, color=COR[seg], alpha=0.12, label="IC 95% do ótimo")
        ax.plot(S.GRADE * 100, m, color=COR[seg], lw=2, label="estimada")
        ax.plot(verd["desconto"] * 100, verd["margem"] / 1000, color="black", ls="--", lw=1, label="verdade plantada")
        ax.set_title(f"{seg} ({len(g)} cotações)")
        ax.set_xlabel("Desconto (%)")
        ax.axvline(15, color="grey", lw=0.8, ls=":")
    axs[0].set_ylabel("Margem esperada por cotação (R$ mil, 12 meses)")
    axs[0].legend(fontsize=8)
    fig.suptitle("Simulação: margem esperada por desconto; a linha pontilhada cinza é o limite de aprovação (15%)")
    _salvar(fig, caminho)


def ingenuo(q: pd.DataFrame, caminho: Path, seg: str = "Médio"):
    g = q[q["segmento"] == seg]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(S.GRADE * 100, A.curva(g, A.ajustar(g)) / 1000, lw=2, color=COR[seg], label="com concorrente no modelo")
    ax.plot(S.GRADE * 100, A.curva(g, A.ajustar(g, False), False) / 1000, lw=2, ls="--", color="grey",
            label="só desconto e resultado")
    ax.set_xlabel("Desconto (%)")
    ax.set_ylabel("Margem esperada por cotação (R$ mil)")
    ax.set_title(f"{seg}: ignorar o concorrente esconde o efeito do desconto")
    ax.legend()
    _salvar(fig, caminho)
