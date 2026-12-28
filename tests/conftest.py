"""Fixtures compartilhadas: carteira, modelo e artefatos em diretório temporário."""

from __future__ import annotations

import pytest

from explainable_credit_lab.dados import gerar_carteira
from explainable_credit_lab.equidade import auditar_carteira
from explainable_credit_lab.modelo import treinar_modelo


@pytest.fixture(scope="session")
def carteira():
    return gerar_carteira()


@pytest.fixture(scope="session")
def treino(carteira):
    return treinar_modelo(quadro=carteira, persistir=False)


@pytest.fixture(scope="session")
def equidade(treino):
    return auditar_carteira(treino["carteira_escorada"], persistir=False)
