"""Testes da ficha do modelo e dos pareceres em Markdown."""

from __future__ import annotations

from explainable_credit_lab.governanca import gerar_model_card
from explainable_credit_lab.parecer import montar_parecer_carteira, montar_parecer_proposta


def test_model_card_em_portugues(treino, equidade):
    metricas = {k: v for k, v in treino.items() if k not in {"carteira_escorada", "pacote"}}
    texto = gerar_model_card(metricas_pacote=metricas, equidade=equidade, persistir=False)
    for trecho in (
        "Ficha do modelo",
        "Origem dos dados",
        "100% sintética",
        "AUC-ROC",
        "Auditoria de equidade",
        "Limitações conhecidas",
        "Plano de monitoramento",
        "faixa etária",
    ):
        assert trecho.lower() in texto.lower()
    assert "Caixa" not in texto


def test_parecer_individual_offline(treino, carteira):
    proposta = carteira.iloc[3].to_dict()
    texto = montar_parecer_proposta(proposta, pacote=treino["pacote"], permitir_ia=False)
    assert "Parecer de crédito" in texto
    assert "Probabilidade de inadimplência" in texto
    assert "Rating" in texto
    assert "Fatores que mais pesaram" in texto
    assert "Narrativa complementar" not in texto


def test_parecer_da_carteira_offline(treino, equidade):
    metricas = {k: v for k, v in treino.items() if k not in {"carteira_escorada", "pacote"}}
    texto = montar_parecer_carteira(
        permitir_ia=False,
        metricas_pacote=metricas,
        equidade=equidade,
    )
    assert "Relatório executivo" in texto
    assert "AUC-ROC" in texto
    assert "Equidade" in texto
