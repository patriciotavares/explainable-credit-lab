"""Auditoria de equidade por faixa etária e região, com a regra dos 80%."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from explainable_credit_lab.caminhos import caminho_equidade, pasta_artefatos
from explainable_credit_lab.constantes import (
    COLUNA_ALVO,
    COLUNAS_AUDITORIA,
    SEMAFORO_ADEQUADO,
    SEMAFORO_ATENCAO,
)


def classificar_semaforo(razao: float) -> str:
    """Aplica o semáforo da regra dos 80% sobre a razão de impacto díspar."""
    if razao >= SEMAFORO_ADEQUADO:
        return "Adequado"
    if razao >= SEMAFORO_ATENCAO:
        return "Atenção"
    return "Alerta"


def _taxa_falso_negativo(grupo: pd.DataFrame) -> float | None:
    """Entre os inadimplentes, fração aprovada automaticamente pela política."""
    inadimplentes = grupo[grupo[COLUNA_ALVO] == 1]
    if inadimplentes.empty:
        return None
    return float((inadimplentes["decisao"] == "Aprovar").mean())


def auditar_atributo(carteira: pd.DataFrame, atributo: str) -> dict[str, Any]:
    """Calcula aprovação, PD média, falso negativo e impacto díspar por grupo."""
    if atributo not in carteira.columns:
        raise ValueError(f"Atributo de auditoria ausente: {atributo}")
    if "decisao" not in carteira.columns or "probabilidade_inadimplencia" not in carteira.columns:
        raise ValueError("A carteira precisa estar escorada com decisão e PD.")

    linhas = []
    for grupo, recorte in carteira.groupby(atributo, dropna=False):
        taxa_aprovacao = float((recorte["decisao"] == "Aprovar").mean())
        linhas.append(
            {
                "grupo": str(grupo),
                "n": int(len(recorte)),
                "taxa_aprovacao": taxa_aprovacao,
                "pd_media": float(recorte["probabilidade_inadimplencia"].mean()),
                "taxa_falso_negativo": _taxa_falso_negativo(recorte),
                "taxa_inadimplencia": float(recorte[COLUNA_ALVO].mean())
                if COLUNA_ALVO in recorte.columns
                else None,
            }
        )

    if not linhas:
        raise ValueError(f"Não há grupos para auditar em {atributo}.")

    referencia = max(linhas, key=lambda item: item["taxa_aprovacao"])
    taxa_ref = referencia["taxa_aprovacao"] if referencia["taxa_aprovacao"] > 0 else 1e-9
    for item in linhas:
        razao = float(item["taxa_aprovacao"] / taxa_ref)
        item["razao_impacto_dispar"] = razao
        item["semaforo"] = classificar_semaforo(razao)
        item["grupo_referencia"] = referencia["grupo"]

    pior = min(linhas, key=lambda item: item["razao_impacto_dispar"])
    return {
        "atributo": atributo,
        "grupo_referencia": referencia["grupo"],
        "taxa_aprovacao_referencia": referencia["taxa_aprovacao"],
        "grupos": sorted(linhas, key=lambda item: item["grupo"]),
        "pior_razao": pior["razao_impacto_dispar"],
        "pior_semaforo": pior["semaforo"],
        "pior_grupo": pior["grupo"],
    }


def auditar_carteira(carteira: pd.DataFrame, persistir: bool = True) -> dict[str, Any]:
    """Audita faixa etária e região e, se pedido, grava o resultado."""
    resultado = {
        "regra": (
            "Razão de impacto díspar = taxa de aprovação do grupo / taxa do grupo "
            "com maior aprovação. Semáforo: Adequado se ≥ 0,80; Atenção se 0,70–0,79; "
            "Alerta se < 0,70."
        ),
        "definicao_falso_negativo": (
            "Entre as propostas que de fato inadimpliram, percentual aprovado "
            "automaticamente pela política. Mede risco de crédito mal capturado."
        ),
        "atributos": {},
    }
    for atributo in COLUNAS_AUDITORIA:
        resultado["atributos"][atributo] = auditar_atributo(carteira, atributo)

    if persistir:
        pasta_artefatos().mkdir(parents=True, exist_ok=True)
        caminho_equidade().write_text(
            json.dumps(resultado, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return resultado


def carregar_equidade() -> dict[str, Any]:
    origem = caminho_equidade()
    if not origem.is_file():
        raise FileNotFoundError(
            "Auditoria de equidade ainda não gerada. Execute o comando treinar."
        )
    return json.loads(origem.read_text(encoding="utf-8"))
