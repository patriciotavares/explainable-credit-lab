"""Testes da carteira sintética reproduzível."""

from __future__ import annotations

import pandas as pd

from explainable_credit_lab.constantes import COLUNAS_AUDITORIA, COLUNAS_MODELO
from explainable_credit_lab.dados import gerar_carteira, matriz_atributos, validar_carteira


def test_semente_reproduz_a_mesma_carteira():
    a = gerar_carteira(n_propostas=200, semente=42)
    b = gerar_carteira(n_propostas=200, semente=42)
    pd.testing.assert_frame_equal(a, b)


def test_sementes_diferentes_alteram_a_carteira():
    a = gerar_carteira(n_propostas=200, semente=42)
    b = gerar_carteira(n_propostas=200, semente=7)
    assert not a["renda_mensal"].equals(b["renda_mensal"])


def test_carteira_padrao_tem_colunas_e_volume(carteira):
    validar_carteira(carteira)
    assert len(carteira) == 3000
    for coluna in (*COLUNAS_MODELO, *COLUNAS_AUDITORIA, "inadimplente", "id_proposta"):
        assert coluna in carteira.columns


def test_atributos_do_modelo_excluem_demografia(carteira):
    matriz = matriz_atributos(carteira)
    assert list(matriz.columns) == list(COLUNAS_MODELO)
    assert "faixa_etaria" not in matriz.columns
    assert "regiao" not in matriz.columns


def test_relacao_economica_do_alvo(carteira):
    alto_dti = carteira.loc[carteira["comprometimento_renda"] > 0.45, "inadimplente"].mean()
    baixo_dti = carteira.loc[carteira["comprometimento_renda"] < 0.25, "inadimplente"].mean()
    muitos_atrasos = carteira.loc[carteira["atrasos_12m"] >= 2, "inadimplente"].mean()
    sem_atraso = carteira.loc[carteira["atrasos_12m"] == 0, "inadimplente"].mean()
    assert alto_dti > baixo_dti
    assert muitos_atrasos > sem_atraso
    assert 0.08 < carteira["inadimplente"].mean() < 0.25
