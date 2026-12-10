import numpy as np
import pandas as pd
import pytest

from cpq import analise as A
from cpq import historico as H
from cpq import simulacao as S


@pytest.fixture(scope="module")
def q():
    return S.cotacoes()


def test_sql_e_python_dao_a_mesma_tabela():
    py, sql = H.por_faixa(), H.por_sql()
    assert list(py["faixa"].astype(str)) == list(sql["faixa"])
    assert py["negocios"].tolist() == sql["negocios"].astype(int).tolist()
    assert py["ganhos"].tolist() == sql["ganhos"].astype(int).tolist()
    assert np.allclose(py["cedido_ano_nos_ganhos"], sql["cedido_ano_nos_ganhos"])


def test_cinco_por_cento_exato_fica_em_ate_5():
    n = pd.DataFrame({"desconto": [0.0, 0.05, 0.050001, 0.10, 0.15], "ganhou": [True] * 5, "cedido_mes": [0.0] * 5})
    assert H.por_faixa(n)["negocios"].tolist() == [1, 1, 2, 1]


def test_historico_nao_passa_de_15_e_o_efeito_inclui_zero():
    assert H.resumo()["desconto_max_item"] == 0.15
    lo, hi = H.efeito()["ic"]
    assert lo < 0 < hi


def test_wilson_fica_entre_0_e_1():
    lo, hi = H.wilson(0, 10)
    assert lo == pytest.approx(0, abs=1e-12) and 0 < hi < 1
    lo, hi = H.wilson(61, 159)
    assert lo < 61 / 159 < hi


def test_simulacao_reproduz_com_a_mesma_semente(q):
    pd.testing.assert_frame_equal(q, S.cotacoes())
    assert len(q) == S.N and set(q["desconto"]) <= set(S.NIVEIS)
    assert (q["custo_mes"] < q["lista_mes"]).all()


def test_concorrente_puxa_o_desconto(q):
    m = q.groupby("concorrente")["desconto"].mean()
    assert m[True] > m[False] + 0.04


def test_analise_nao_le_as_premissas(q, monkeypatch):
    antes = A.por_segmento(q, reamostragens=20)
    monkeypatch.setattr(S, "ALFA", {"PME": 9.0, "Médio": 9.0, "Grande": 9.0})
    monkeypatch.setattr(S, "BETA", {"PME": -9.0, "Médio": -9.0, "Grande": -9.0})
    monkeypatch.setattr(S, "EFEITO_CONCORRENTE", 9.0)
    pd.testing.assert_frame_equal(antes, A.por_segmento(q, reamostragens=20))


def test_verdade_plantada_dentro_do_intervalo(q):
    r = A.por_segmento(q, reamostragens=300).set_index("segmento")
    for seg, d in S.otimo(S.verdade(q)).items():
        assert r.loc[seg, "ic_baixo"] <= d <= r.loc[seg, "ic_alto"], seg


def test_ignorar_o_concorrente_subestima_o_desconto(q):
    r = A.por_segmento(q, reamostragens=5)
    assert (r["beta_ingenuo"] < r["beta"]).all()


def test_politica_sem_alvo_nao_muda_nada(q):
    t = A.politica(q, {"PME": None, "Médio": None, "Grande": None})
    assert np.allclose(t["diferenca_ano"], 0)


def test_faixa_contem_o_otimo():
    m = np.array([1.0, 2.0, 3.0, 2.99] + [0.0] * (len(S.GRADE) - 4))
    assert A.faixa(m) == (0.02, 0.03)


def test_curva_errada_e_extrapolacao_enganam_a_analise(monkeypatch):
    """O achado das falhas provocadas: com histórico até 15% e efeito que satura, a PME recebe um ótimo
    acima de 15% com intervalo estreito, e a verdade fica fora dele."""
    from cpq import falhas as F
    monkeypatch.setattr(F, "REAMOSTRAGENS", 60)
    r = F.cenario("x", teto_observado=0.15, forma="satura").set_index("segmento").loc["PME"]
    assert r.otimo_verdadeiro == 0.15
    assert r.otimo_estimado > 0.20 and not r.verdade_no_ic
    assert r.margem_perdida_pct > 10
