"""Explicações individuais com SHAP e rótulos legíveis em português."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import shap

from explainable_credit_lab.constantes import COLUNAS_MODELO, ROTULOS_ATRIBUTOS
from explainable_credit_lab.modelo import carregar_pacote


def _valores_shap(explainer: shap.TreeExplainer, matriz: pd.DataFrame) -> np.ndarray:
    """Extrai a contribuição da classe inadimplente, estável entre versões do SHAP."""
    bruto = explainer.shap_values(matriz)
    if isinstance(bruto, list):
        valores = np.asarray(bruto[1] if len(bruto) > 1 else bruto[0])
    else:
        valores = np.asarray(bruto)
    if valores.ndim == 3:
        # Formato (n, atributos, classes) em algumas versões.
        valores = valores[:, :, -1]
    return valores


def criar_explicador(pacote: dict[str, Any] | None = None) -> shap.TreeExplainer:
    if pacote is None:
        pacote = carregar_pacote()
    return shap.TreeExplainer(pacote["modelo"])


def explicar_proposta(
    proposta: dict[str, Any],
    pacote: dict[str, Any] | None = None,
    top_n: int = 5,
) -> dict[str, Any]:
    """Calcula as contribuições SHAP de uma proposta e traduz os atributos."""
    if pacote is None:
        pacote = carregar_pacote()
    linha = {coluna: proposta[coluna] for coluna in COLUNAS_MODELO}
    matriz = pd.DataFrame([linha], columns=list(COLUNAS_MODELO))
    explicador = criar_explicador(pacote)
    valores = _valores_shap(explicador, matriz)[0]
    valor_base = explicador.expected_value
    if isinstance(valor_base, (list, np.ndarray)):
        base = float(np.asarray(valor_base).reshape(-1)[-1])
    else:
        base = float(valor_base)

    fatores = []
    for coluna, contribuicao in zip(COLUNAS_MODELO, valores, strict=True):
        fatores.append(
            {
                "atributo": coluna,
                "rotulo": ROTULOS_ATRIBUTOS[coluna],
                "valor": linha[coluna],
                "contribuicao": float(contribuicao),
                "efeito": "aumenta o risco" if contribuicao > 0 else "reduz o risco",
            }
        )
    fatores_ordenados = sorted(fatores, key=lambda item: abs(item["contribuicao"]), reverse=True)
    aumentam = [item for item in fatores_ordenados if item["contribuicao"] > 0][:top_n]
    reduzem = [item for item in fatores_ordenados if item["contribuicao"] < 0][:top_n]
    return {
        "valor_base": base,
        "fatores": fatores_ordenados,
        "aumentam_risco": aumentam,
        "reduzem_risco": reduzem,
        "top_fatores": fatores_ordenados[:top_n],
    }


def importancia_media(
    quadro: pd.DataFrame,
    pacote: dict[str, Any] | None = None,
    amostra: int = 400,
) -> list[dict[str, Any]]:
    """Importância média absoluta das contribuições SHAP na carteira."""
    if pacote is None:
        pacote = carregar_pacote()
    matriz = quadro.loc[:, list(COLUNAS_MODELO)]
    if len(matriz) > amostra:
        matriz = matriz.sample(n=amostra, random_state=42)
    explicador = criar_explicador(pacote)
    valores = np.abs(_valores_shap(explicador, matriz)).mean(axis=0)
    itens = [
        {
            "atributo": coluna,
            "rotulo": ROTULOS_ATRIBUTOS[coluna],
            "importancia": float(valor),
        }
        for coluna, valor in zip(COLUNAS_MODELO, valores, strict=True)
    ]
    return sorted(itens, key=lambda item: item["importancia"], reverse=True)
