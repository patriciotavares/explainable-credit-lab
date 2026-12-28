"""Testes das explicações SHAP em português."""

from __future__ import annotations

from explainable_credit_lab.constantes import ROTULOS_ATRIBUTOS
from explainable_credit_lab.explicabilidade import explicar_proposta, importancia_media


def test_explicacao_traz_rotulos_e_efeitos(treino, carteira):
    proposta = carteira.iloc[10].to_dict()
    explicacao = explicar_proposta(proposta, pacote=treino["pacote"])
    assert explicacao["fatores"]
    rotulos = {item["rotulo"] for item in explicacao["fatores"]}
    assert "Comprometimento de renda" in rotulos
    assert "Escore externo" in rotulos
    for item in explicacao["fatores"]:
        assert item["rotulo"] == ROTULOS_ATRIBUTOS[item["atributo"]]
        assert item["efeito"] in {"aumenta o risco", "reduz o risco"}
    assert explicacao["aumentam_risco"] or explicacao["reduzem_risco"]


def test_importancia_media_cobre_todos_os_atributos(treino, carteira):
    itens = importancia_media(carteira, pacote=treino["pacote"], amostra=80)
    assert len(itens) == 8
    assert itens[0]["importancia"] >= itens[-1]["importancia"]
    assert all(item["rotulo"] for item in itens)
