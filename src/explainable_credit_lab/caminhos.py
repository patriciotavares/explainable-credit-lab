"""Caminhos estáveis do repositório, independentes do diretório de trabalho."""

from __future__ import annotations

from pathlib import Path


def raiz_projeto() -> Path:
    """Devolve a raiz do repositório a partir deste arquivo."""
    return Path(__file__).resolve().parents[2]


def pasta_dados() -> Path:
    return raiz_projeto() / "dados"


def pasta_artefatos() -> Path:
    return raiz_projeto() / "artefatos"


def caminho_amostra() -> Path:
    return pasta_dados() / "amostra_propostas.csv"


def caminho_exemplo_proposta() -> Path:
    return pasta_dados() / "exemplo_proposta.json"


def caminho_modelo() -> Path:
    return pasta_artefatos() / "modelo.joblib"


def caminho_metricas() -> Path:
    return pasta_artefatos() / "metricas.json"


def caminho_equidade() -> Path:
    return pasta_artefatos() / "equidade.json"


def caminho_curvas() -> Path:
    return pasta_artefatos() / "curvas.json"


def caminho_carteira_escorada() -> Path:
    return pasta_artefatos() / "carteira_escorada.csv"


def caminho_model_card() -> Path:
    return pasta_artefatos() / "model_card.md"
