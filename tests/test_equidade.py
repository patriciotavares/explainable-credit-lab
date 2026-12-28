"""Testes da auditoria de equidade e do semáforo da regra dos 80%."""

from __future__ import annotations

from explainable_credit_lab.equidade import classificar_semaforo


def test_semaforo_da_regra_dos_oitenta():
    assert classificar_semaforo(0.80) == "Adequado"
    assert classificar_semaforo(0.95) == "Adequado"
    assert classificar_semaforo(0.79) == "Atenção"
    assert classificar_semaforo(0.70) == "Atenção"
    assert classificar_semaforo(0.69) == "Alerta"


def test_auditoria_por_faixa_e_regiao(equidade):
    for atributo in ("faixa_etaria", "regiao"):
        bloco = equidade["atributos"][atributo]
        assert bloco["grupos"]
        assert bloco["grupo_referencia"]
        for item in bloco["grupos"]:
            assert 0.0 <= item["taxa_aprovacao"] <= 1.0
            assert item["pd_media"] > 0
            assert item["razao_impacto_dispar"] > 0
            assert item["semaforo"] in {"Adequado", "Atenção", "Alerta"}
            if item["taxa_falso_negativo"] is not None:
                assert 0.0 <= item["taxa_falso_negativo"] <= 1.0
