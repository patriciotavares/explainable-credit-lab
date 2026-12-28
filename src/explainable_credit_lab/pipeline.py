"""Orquestra geração, treino, equidade e ficha do modelo."""

from __future__ import annotations

from typing import Any

from explainable_credit_lab.dados import carregar_carteira, gerar_e_salvar
from explainable_credit_lab.equidade import auditar_carteira
from explainable_credit_lab.governanca import gerar_model_card
from explainable_credit_lab.modelo import treinar_modelo


def executar_treino(semente: int = 42) -> dict[str, Any]:
    """Treina o modelo, audita equidade e gera a ficha técnica."""
    try:
        carteira = carregar_carteira()
    except FileNotFoundError:
        carteira = gerar_e_salvar(semente=semente)
    treino = treinar_modelo(quadro=carteira, semente=semente, persistir=True)
    equidade = auditar_carteira(treino["carteira_escorada"], persistir=True)
    metricas_publicas = {
        chave: valor
        for chave, valor in treino.items()
        if chave not in {"carteira_escorada", "pacote"}
    }
    ficha = gerar_model_card(metricas_pacote=metricas_publicas, equidade=equidade, persistir=True)
    return {
        "treino": treino,
        "equidade": equidade,
        "model_card": ficha,
        "metricas": metricas_publicas,
    }
