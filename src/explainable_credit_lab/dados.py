"""Geração reproduzível da carteira sintética de propostas de crédito PF."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from explainable_credit_lab.caminhos import caminho_amostra, pasta_dados
from explainable_credit_lab.constantes import (
    COLUNA_ALVO,
    COLUNA_ID,
    COLUNAS_AUDITORIA,
    COLUNAS_MODELO,
    FAIXAS_ETARIAS,
    N_PROPOSTAS_PADRAO,
    PRAZOS_MESES,
    REGIOES,
    SEMENTE_PADRAO,
)

# Efeitos regionais sintéticos apenas para criar correlação observável na auditoria.
# A região e a faixa etária NÃO entram como atributos do modelo.
_AJUSTE_REGIAO = {
    "Norte": {"renda": -0.14, "score": -24, "dti": 0.032},
    "Nordeste": {"renda": -0.11, "score": -18, "dti": 0.026},
    "Centro-Oeste": {"renda": 0.01, "score": 3, "dti": 0.00},
    "Sudeste": {"renda": 0.07, "score": 12, "dti": -0.014},
    "Sul": {"renda": 0.06, "score": 10, "dti": -0.012},
}
_PESOS_REGIAO = np.array([0.09, 0.22, 0.10, 0.42, 0.17])
_PESOS_IDADE = np.array([0.12, 0.28, 0.26, 0.22, 0.12])


def _sigmoide(valor: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-valor))


def gerar_carteira(
    n_propostas: int = N_PROPOSTAS_PADRAO,
    semente: int = SEMENTE_PADRAO,
) -> pd.DataFrame:
    """Gera propostas fictícias com relações econômicas coerentes de varejo.

    A semente fixa garante reprodutibilidade. Faixa etária e região existem
    somente para auditoria de equidade e não são usadas no modelo.
    """
    if n_propostas < 50:
        raise ValueError("A carteira sintética precisa de pelo menos 50 propostas.")

    rng = np.random.default_rng(semente)
    regioes = rng.choice(REGIOES, size=n_propostas, p=_PESOS_REGIAO)
    faixas = rng.choice(FAIXAS_ETARIAS, size=n_propostas, p=_PESOS_IDADE)

    ajuste_renda = np.array([_AJUSTE_REGIAO[r]["renda"] for r in regioes])
    ajuste_score = np.array([_AJUSTE_REGIAO[r]["score"] for r in regioes])
    ajuste_dti = np.array([_AJUSTE_REGIAO[r]["dti"] for r in regioes])

    idade_renda = np.select(
        [faixas == "18-24", faixas == "25-34", faixas == "35-44", faixas == "45-59"],
        [-0.22, -0.04, 0.08, 0.12],
        default=0.02,
    )
    idade_relacionamento = np.select(
        [faixas == "18-24", faixas == "25-34", faixas == "35-44", faixas == "45-59"],
        [10, 26, 54, 96],
        default=132,
    )

    renda = rng.lognormal(mean=8.55 + ajuste_renda + idade_renda, sigma=0.38, size=n_propostas)
    renda = np.clip(renda, 1412.0, 45000.0)

    score = rng.normal(loc=640 + ajuste_score + 18 * idade_renda, scale=78, size=n_propostas)
    score = np.clip(np.rint(score), 300, 900).astype(int)

    atrasos_lambda = np.clip(1.35 - (score - 500) / 280, 0.08, 2.8)
    atrasos = rng.poisson(atrasos_lambda).astype(int)
    atrasos = np.clip(atrasos, 0, 8)

    dti = rng.beta(2.2, 4.4, size=n_propostas) * 0.72 + 0.08 + ajuste_dti
    dti = np.clip(dti + 0.012 * atrasos, 0.05, 0.85)

    prazo = rng.choice(PRAZOS_MESES, size=n_propostas, p=[0.08, 0.18, 0.16, 0.22, 0.18, 0.12, 0.06])
    multiplo = rng.uniform(1.4, 9.5, size=n_propostas) * (0.75 + dti)
    valor = np.clip(renda * multiplo, 800.0, 120000.0)

    relacionamento = idade_relacionamento + rng.integers(-6, 37, size=n_propostas)
    relacionamento = np.clip(relacionamento, 0, 240).astype(int)

    garantia = rng.random(n_propostas) < np.clip(0.18 + (score - 600) / 900, 0.08, 0.42)
    garantia = garantia.astype(int)

    razao_valor_renda = valor / np.maximum(renda, 1.0)
    logit = (
        -3.55
        + 3.35 * dti
        + 0.42 * atrasos
        - 0.0082 * (score - 620)
        + 0.062 * razao_valor_renda
        + 0.011 * prazo
        - 0.0055 * relacionamento
        - 0.58 * garantia
        - 0.000018 * (renda - 5000)
        + rng.normal(0.0, 0.22, size=n_propostas)
    )
    probabilidade = _sigmoide(logit)
    inadimplente = (rng.random(n_propostas) < probabilidade).astype(int)

    quadro = pd.DataFrame(
        {
            COLUNA_ID: [f"PROP-{indice:05d}" for indice in range(1, n_propostas + 1)],
            "renda_mensal": np.round(renda, 2),
            "comprometimento_renda": np.round(dti, 4),
            "valor_solicitado": np.round(valor, 2),
            "prazo_meses": prazo.astype(int),
            "tempo_relacionamento_meses": relacionamento,
            "atrasos_12m": atrasos,
            "score_externo": score,
            "possui_garantia": garantia,
            "faixa_etaria": faixas,
            "regiao": regioes,
            COLUNA_ALVO: inadimplente,
        }
    )
    return quadro


def validar_carteira(quadro: pd.DataFrame) -> None:
    """Confere colunas obrigatórias e faixas mínimas da base sintética."""
    obrigatorias = [COLUNA_ID, *COLUNAS_MODELO, *COLUNAS_AUDITORIA, COLUNA_ALVO]
    faltando = [coluna for coluna in obrigatorias if coluna not in quadro.columns]
    if faltando:
        raise ValueError("Colunas ausentes na carteira: " + ", ".join(faltando))
    if quadro.empty:
        raise ValueError("A carteira sintética está vazia.")
    if not set(quadro["faixa_etaria"]).issubset(set(FAIXAS_ETARIAS)):
        raise ValueError("Há faixa etária fora do dicionário sintético.")
    if not set(quadro["regiao"]).issubset(set(REGIOES)):
        raise ValueError("Há região fora do dicionário sintético.")
    if quadro[COLUNA_ALVO].nunique() < 2:
        raise ValueError("O alvo inadimplente precisa ter as duas classes.")


def salvar_carteira(quadro: pd.DataFrame, caminho: Path | None = None) -> Path:
    """Grava a carteira em CSV com cabeçalho estável."""
    validar_carteira(quadro)
    destino = Path(caminho) if caminho else caminho_amostra()
    destino.parent.mkdir(parents=True, exist_ok=True)
    quadro.to_csv(destino, index=False)
    return destino


def carregar_carteira(caminho: Path | None = None) -> pd.DataFrame:
    """Lê a amostra sintética versionada ou um CSV informado."""
    origem = Path(caminho) if caminho else caminho_amostra()
    if not origem.is_file():
        raise FileNotFoundError(
            f"Amostra sintética não encontrada em {origem}. "
            "Execute o comando gerar-dados antes de treinar."
        )
    quadro = pd.read_csv(origem)
    validar_carteira(quadro)
    return quadro


def gerar_e_salvar(
    n_propostas: int = N_PROPOSTAS_PADRAO,
    semente: int = SEMENTE_PADRAO,
    caminho: Path | None = None,
) -> pd.DataFrame:
    """Gera a carteira, valida e grava a amostra pronta."""
    pasta_dados().mkdir(parents=True, exist_ok=True)
    quadro = gerar_carteira(n_propostas=n_propostas, semente=semente)
    salvar_carteira(quadro, caminho=caminho)
    return quadro


def matriz_atributos(quadro: pd.DataFrame) -> pd.DataFrame:
    """Separa apenas os atributos usados pelo modelo, sem dados de auditoria."""
    faltando = [coluna for coluna in COLUNAS_MODELO if coluna not in quadro.columns]
    if faltando:
        raise ValueError("Atributos do modelo ausentes: " + ", ".join(faltando))
    return quadro.loc[:, list(COLUNAS_MODELO)].copy()
