"""Treino do motor de PD, métricas clássicas de crédito e política de decisão."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import brier_score_loss, confusion_matrix, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split

from explainable_credit_lab.caminhos import (
    caminho_carteira_escorada,
    caminho_curvas,
    caminho_metricas,
    caminho_modelo,
    pasta_artefatos,
)
from explainable_credit_lab.constantes import (
    COLUNA_ALVO,
    COLUNAS_MODELO,
    DECISAO_POR_RATING,
    FAIXAS_RATING,
    LIMIAR_CLASSIFICACAO,
    NOME_MODELO,
    SEMENTE_PADRAO,
    VERSAO_MODELO,
)
from explainable_credit_lab.dados import carregar_carteira, matriz_atributos


def atribuir_rating(probabilidade: float) -> str:
    """Converte PD em faixa de rating de A (menor risco) a E (maior risco)."""
    pd_limitada = float(np.clip(probabilidade, 0.0, 1.0))
    for rating, minimo, maximo in FAIXAS_RATING:
        if minimo <= pd_limitada < maximo:
            return rating
    return "E"


def decidir_proposta(rating: str) -> str:
    """Aplica a política educacional: Aprovar, Mesa de Crédito ou Recusar."""
    if rating not in DECISAO_POR_RATING:
        raise ValueError(f"Rating desconhecido: {rating}")
    return DECISAO_POR_RATING[rating]


def estatistica_ks(y_verdadeiro: np.ndarray, pontuacao: np.ndarray) -> float:
    """Calcula o KS como a maior distância entre as distribuições acumuladas."""
    y = np.asarray(y_verdadeiro).astype(int)
    s = np.asarray(pontuacao).astype(float)
    if y.size == 0:
        raise ValueError("Não há observações para calcular o KS.")
    ordem = np.argsort(s)
    y_ordenado = y[ordem]
    n_maus = max(int(y_ordenado.sum()), 1)
    n_bons = max(int((1 - y_ordenado).sum()), 1)
    acum_maus = np.cumsum(y_ordenado) / n_maus
    acum_bons = np.cumsum(1 - y_ordenado) / n_bons
    return float(np.max(np.abs(acum_maus - acum_bons)))


def curva_ks(y_verdadeiro: np.ndarray, pontuacao: np.ndarray) -> dict[str, list[float]]:
    """Monta pontos da curva KS para o painel, em percentil da carteira."""
    y = np.asarray(y_verdadeiro).astype(int)
    s = np.asarray(pontuacao).astype(float)
    ordem = np.argsort(s)
    y_ordenado = y[ordem]
    n = len(y_ordenado)
    n_maus = max(int(y_ordenado.sum()), 1)
    n_bons = max(int((1 - y_ordenado).sum()), 1)
    acum_maus = np.cumsum(y_ordenado) / n_maus
    acum_bons = np.cumsum(1 - y_ordenado) / n_bons
    passo = max(n // 80, 1)
    indices = list(range(0, n, passo))
    if indices[-1] != n - 1:
        indices.append(n - 1)
    percentil = [(i + 1) / n for i in indices]
    return {
        "percentil": percentil,
        "acumulado_inadimplentes": [float(acum_maus[i]) for i in indices],
        "acumulado_adimplentes": [float(acum_bons[i]) for i in indices],
        "ks": float(np.max(np.abs(acum_maus - acum_bons))),
    }


def curva_roc_pontos(y_verdadeiro: np.ndarray, pontuacao: np.ndarray) -> dict[str, list[float]]:
    fpr, tpr, _ = roc_curve(y_verdadeiro, pontuacao)
    passo = max(len(fpr) // 80, 1)
    indices = list(range(0, len(fpr), passo))
    if indices[-1] != len(fpr) - 1:
        indices.append(len(fpr) - 1)
    return {
        "taxa_falso_positivo": [float(fpr[i]) for i in indices],
        "taxa_verdadeiro_positivo": [float(tpr[i]) for i in indices],
    }


def calcular_metricas(
    y_verdadeiro: np.ndarray,
    probabilidade: np.ndarray,
    limiar: float = LIMIAR_CLASSIFICACAO,
) -> dict[str, Any]:
    """Calcula AUC-ROC, KS, Gini, Brier e matriz de confusão."""
    y = np.asarray(y_verdadeiro).astype(int)
    p = np.asarray(probabilidade).astype(float)
    auc = float(roc_auc_score(y, p))
    ks = estatistica_ks(y, p)
    gini = float(2 * auc - 1)
    brier = float(brier_score_loss(y, p))
    previsto = (p >= limiar).astype(int)
    matriz = confusion_matrix(y, previsto, labels=[0, 1])
    vn, fp, fn, vp = (int(matriz[0, 0]), int(matriz[0, 1]), int(matriz[1, 0]), int(matriz[1, 1]))
    return {
        "auc_roc": auc,
        "ks": ks,
        "gini": gini,
        "brier": brier,
        "limiar_classificacao": limiar,
        "matriz_confusao": {
            "verdadeiro_negativo": vn,
            "falso_positivo": fp,
            "falso_negativo": fn,
            "verdadeiro_positivo": vp,
        },
        "n_teste": int(len(y)),
        "taxa_inadimplencia_teste": float(y.mean()),
    }


def _novo_classificador(semente: int) -> GradientBoostingClassifier:
    return GradientBoostingClassifier(
        n_estimators=80,
        learning_rate=0.08,
        max_depth=3,
        min_samples_leaf=20,
        subsample=0.9,
        random_state=semente,
    )


def treinar_modelo(
    quadro: pd.DataFrame | None = None,
    semente: int = SEMENTE_PADRAO,
    persistir: bool = True,
) -> dict[str, Any]:
    """Treina o classificador, escora a carteira e grava artefatos."""
    if quadro is None:
        quadro = carregar_carteira()
    atributos = matriz_atributos(quadro)
    alvo = quadro[COLUNA_ALVO].astype(int)

    x_treino, x_teste, y_treino, y_teste = train_test_split(
        atributos,
        alvo,
        test_size=0.30,
        random_state=semente,
        stratify=alvo,
    )
    modelo = _novo_classificador(semente)
    modelo.fit(x_treino, y_treino)

    probabilidade_teste = modelo.predict_proba(x_teste)[:, 1]
    metricas = calcular_metricas(y_teste.to_numpy(), probabilidade_teste)
    curvas = {
        "roc": curva_roc_pontos(y_teste.to_numpy(), probabilidade_teste),
        "ks": curva_ks(y_teste.to_numpy(), probabilidade_teste),
    }

    probabilidade_carteira = modelo.predict_proba(atributos)[:, 1]
    escorada = quadro.copy()
    escorada["probabilidade_inadimplencia"] = probabilidade_carteira
    escorada["rating"] = [atribuir_rating(p) for p in probabilidade_carteira]
    escorada["decisao"] = [decidir_proposta(r) for r in escorada["rating"]]

    distribuicao_rating = (
        escorada["rating"].value_counts().reindex(["A", "B", "C", "D", "E"], fill_value=0).to_dict()
    )
    distribuicao_decisao = escorada["decisao"].value_counts().to_dict()
    taxa_aprovacao = float((escorada["decisao"] == "Aprovar").mean())
    pd_media = float(escorada["probabilidade_inadimplencia"].mean())

    pacote = {
        "modelo": modelo,
        "colunas": list(COLUNAS_MODELO),
        "versao": VERSAO_MODELO,
        "nome": NOME_MODELO,
        "semente": semente,
        "limiar": LIMIAR_CLASSIFICACAO,
    }
    resultado = {
        "metricas": metricas,
        "curvas": curvas,
        "n_propostas": int(len(escorada)),
        "taxa_aprovacao": taxa_aprovacao,
        "pd_media": pd_media,
        "taxa_inadimplencia": float(escorada[COLUNA_ALVO].mean()),
        "distribuicao_rating": {str(k): int(v) for k, v in distribuicao_rating.items()},
        "distribuicao_decisao": {str(k): int(v) for k, v in distribuicao_decisao.items()},
        "versao": VERSAO_MODELO,
        "nome": NOME_MODELO,
        "semente": semente,
    }

    if persistir:
        pasta_artefatos().mkdir(parents=True, exist_ok=True)
        joblib.dump(pacote, caminho_modelo())
        caminho_metricas().write_text(
            json.dumps(resultado, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        caminho_curvas().write_text(
            json.dumps(curvas, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        escorada.to_csv(caminho_carteira_escorada(), index=False)

    resultado["carteira_escorada"] = escorada
    resultado["pacote"] = pacote
    return resultado


def carregar_pacote(caminho: Path | None = None) -> dict[str, Any]:
    origem = Path(caminho) if caminho else caminho_modelo()
    if not origem.is_file():
        raise FileNotFoundError(
            "Modelo ainda não treinado. Execute o comando treinar antes de avaliar."
        )
    pacote = joblib.load(origem)
    if "modelo" not in pacote:
        raise ValueError("O arquivo do modelo está incompleto.")
    return pacote


def carregar_metricas() -> dict[str, Any]:
    origem = caminho_metricas()
    if not origem.is_file():
        raise FileNotFoundError("Métricas ainda não geradas. Execute o comando treinar.")
    return json.loads(origem.read_text(encoding="utf-8"))


def prever_probabilidade(pacote: dict[str, Any], atributos: pd.DataFrame) -> np.ndarray:
    modelo = pacote["modelo"]
    colunas = pacote.get("colunas") or list(COLUNAS_MODELO)
    matriz = atributos.loc[:, colunas]
    return modelo.predict_proba(matriz)[:, 1]


def avaliar_proposta(
    proposta: dict[str, Any], pacote: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Escora uma proposta e devolve PD, rating e decisão."""
    if pacote is None:
        pacote = carregar_pacote()
    linha = {}
    for coluna in COLUNAS_MODELO:
        if coluna not in proposta:
            raise ValueError(f"A proposta não informa o campo obrigatório: {coluna}")
        linha[coluna] = proposta[coluna]
    quadro = pd.DataFrame([linha])
    probabilidade = float(prever_probabilidade(pacote, quadro)[0])
    rating = atribuir_rating(probabilidade)
    return {
        "probabilidade_inadimplencia": probabilidade,
        "rating": rating,
        "decisao": decidir_proposta(rating),
        "atributos": linha,
        "versao_modelo": pacote.get("versao", VERSAO_MODELO),
    }


def garantir_artefatos() -> dict[str, Any]:
    """Carrega o treino persistido ou treina na hora, de forma determinística."""
    try:
        pacote = carregar_pacote()
        metricas = carregar_metricas()
        carteira = pd.read_csv(caminho_carteira_escorada())
        curvas = json.loads(caminho_curvas().read_text(encoding="utf-8"))
        return {
            "pacote": pacote,
            "metricas": metricas,
            "carteira_escorada": carteira,
            "curvas": curvas,
        }
    except FileNotFoundError:
        treino = treinar_modelo(persistir=True)
        return {
            "pacote": treino["pacote"],
            "metricas": {
                k: v for k, v in treino.items() if k not in {"carteira_escorada", "pacote"}
            },
            "carteira_escorada": treino["carteira_escorada"],
            "curvas": treino["curvas"],
        }
