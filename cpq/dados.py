"""Negócios do gerador com preço de lista, preço pago e segmento."""
from functools import lru_cache

import pandas as pd
from novatech.config import Config
from novatech.generate import generate

SEGMENTO = {"1-10": "PME", "11-50": "PME", "51-200": "Médio", "201-1000": "Médio", "1000+": "Grande"}
SEGMENTOS = ["PME", "Médio", "Grande"]
FECHADAS = {"Fechada Ganha": True, "Fechada Perdida": False}


@lru_cache(maxsize=1)
def base() -> dict[str, pd.DataFrame]:
    d = generate(Config())
    return {n: d[n] for n in ("opportunities", "opportunity_line_items", "products", "accounts")}


def itens(b: dict | None = None) -> pd.DataFrame:
    """Um item de negócio por linha, com o preço de lista do catálogo e a categoria."""
    b = b or base()
    p = b["products"].rename(columns={"monthly_price": "lista"})[["product_id", "name", "category", "lista"]]
    i = b["opportunity_line_items"].merge(p, on="product_id", how="left", validate="many_to_one")
    i["cedido_mes"] = i["lista"] - i["monthly_price"]
    return i


def negocios(b: dict | None = None) -> pd.DataFrame:
    """Um negócio fechado por linha: lista, pago, desconto médio ponderado, segmento e resultado."""
    b = b or base()
    g = itens(b).groupby("opportunity_id").agg(
        lista_mes=("lista", "sum"), pago_mes=("monthly_price", "sum"),
        cedido_mes=("cedido_mes", "sum"), desconto_max=("discount", "max"), itens=("product_id", "size"))
    g["desconto"] = (1 - g["pago_mes"] / g["lista_mes"]).round(6)  # 5% exato fica em "até 5%"
    o = b["opportunities"][["opportunity_id", "account_id", "type", "stage", "closed_date"]]
    o = o[o["stage"].isin(FECHADAS)].merge(g.reset_index(), on="opportunity_id", validate="one_to_one")
    o = o.merge(b["accounts"][["account_id", "company_size"]], on="account_id", validate="many_to_one")
    o["segmento"] = o["company_size"].map(SEGMENTO)
    o["ganhou"] = o["stage"].map(FECHADAS)
    return o.reset_index(drop=True)
