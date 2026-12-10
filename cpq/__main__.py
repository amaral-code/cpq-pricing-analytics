"""python -m cpq relatorio | historico | simulacao | falhas | crm"""
import json
import sys
from pathlib import Path

import pandas as pd

from . import analise as A
from . import graficos as G
from . import historico as H
from . import simulacao as S

RAIZ = Path(__file__).resolve().parent.parent
ENTREGAS, IMAGENS = RAIZ / "entregas", RAIZ / "imagens"


def _csv(df: pd.DataFrame, nome: str):
    df.to_csv(ENTREGAS / nome, index=False, encoding="utf-8", lineterminator="\n", float_format="%.4f")


def historico():
    t = H.por_faixa()
    _csv(t, "historico_por_faixa.csv")
    G.historico(t, IMAGENS / "1-historico.png")
    return {"resumo": H.resumo(), "efeito": H.efeito()}


def simulacao():
    q = S.cotacoes()
    _csv(q, "cotacoes_simuladas.csv")
    r = A.por_segmento(q)
    _csv(r, "faixa_ideal_por_segmento.csv")
    verdade = S.otimo(S.verdade(q)).to_dict()
    alvo = {"PME": float(r.set_index("segmento").loc["PME", "otimo"]),
            "Médio": float(r.set_index("segmento").loc["Médio", "otimo"]), "Grande": None}
    p = A.politica(q, alvo)
    _csv(p, "politica_recomendada.csv")
    teto = A.politica(q, {"PME": 0.15, "Médio": 0.15, "Grande": None})
    G.curvas(q, r, IMAGENS / "2-margem-por-desconto.png")
    G.ingenuo(q, IMAGENS / "3-vies-do-concorrente.png")
    dentro = {s: bool(r.set_index("segmento").loc[s, "ic_baixo"] <= verdade[s] <= r.set_index("segmento").loc[s, "ic_alto"])
              for s in verdade}
    return {"verdade": verdade, "verdade_no_ic": dentro, "acima_de_15": int((q["desconto"] > 0.15).sum()),
            "ganho_ano_recomendado": float(p["diferenca_ano"].sum()), "ganho_ano_teto_15": float(teto["diferenca_ano"].sum()),
            "margem_ano_atual": float(p["margem_ano_atual"].sum())}


def _arredondar(x):
    """6 casas: o 16º dígito muda entre Windows e Linux e não diz nada."""
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, dict):
        return {k: _arredondar(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [_arredondar(v) for v in x]
    return x


def main(args: list[str]):
    ENTREGAS.mkdir(exist_ok=True)
    IMAGENS.mkdir(exist_ok=True)
    cmd = args[0] if args else "relatorio"
    out = {}
    if cmd in ("relatorio", "historico"):
        out["historico"] = historico()
    if cmd in ("relatorio", "simulacao"):
        out["simulacao"] = simulacao()
    if cmd == "falhas":
        from . import falhas
        f = falhas.todos()
        _csv(f, "falhas.csv")
        print(f.to_string(index=False))
        return
    if cmd == "crm":
        from . import crm
        out["crm"] = crm.carregar(args[1] if len(args) > 1 else "novatech")
    texto = json.dumps(_arredondar(out), ensure_ascii=False, indent=2, default=float)
    (ENTREGAS / "resumo.json").write_text(texto + "\n", encoding="utf-8") if cmd == "relatorio" else None
    print(texto)


if __name__ == "__main__":
    main(sys.argv[1:])
