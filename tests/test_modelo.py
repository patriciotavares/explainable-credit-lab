"""Testes das métricas clássicas de crédito e da política de decisão."""

from __future__ import annotations

import numpy as np

from explainable_credit_lab.modelo import (
    atribuir_rating,
    calcular_metricas,
    decidir_proposta,
    estatistica_ks,
)


def test_auc_ks_gini_e_brier_em_faixas_validas(treino):
    metricas = treino["metricas"]
    assert 0.65 <= metricas["auc_roc"] <= 1.0
    assert 0.15 <= metricas["ks"] <= 1.0
    assert abs(metricas["gini"] - (2 * metricas["auc_roc"] - 1)) < 1e-9
    assert 0.0 < metricas["brier"] < 0.25
    matriz = metricas["matriz_confusao"]
    assert sum(matriz.values()) == metricas["n_teste"]


def test_ks_perfeito_e_ks_aleatorio():
    y = np.array([0, 0, 0, 1, 1, 1])
    assert estatistica_ks(y, np.array([0.1, 0.2, 0.3, 0.7, 0.8, 0.9])) == 1.0
    ks_ruim = estatistica_ks(y, np.array([0.5, 0.5, 0.5, 0.5, 0.5, 0.5]))
    assert 0.0 <= ks_ruim <= 1.0


def test_rating_e_politica_de_decisao():
    assert atribuir_rating(0.03) == "A"
    assert atribuir_rating(0.08) == "B"
    assert atribuir_rating(0.15) == "C"
    assert atribuir_rating(0.25) == "D"
    assert atribuir_rating(0.40) == "E"
    assert decidir_proposta("A") == "Aprovar"
    assert decidir_proposta("C") == "Mesa de Crédito"
    assert decidir_proposta("E") == "Recusar"


def test_carteira_escorada_tem_rating_e_decisao(treino):
    carteira = treino["carteira_escorada"]
    assert set(carteira["rating"]).issubset({"A", "B", "C", "D", "E"})
    assert set(carteira["decisao"]).issubset({"Aprovar", "Mesa de Crédito", "Recusar"})
    assert carteira["rating"].nunique() >= 4


def test_metricas_rejeitam_entrada_vazia():
    try:
        calcular_metricas(np.array([]), np.array([]))
    except ValueError:
        return
    raise AssertionError("Era esperado erro para entrada vazia.")
