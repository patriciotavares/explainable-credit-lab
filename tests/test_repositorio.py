"""Testes de integridade do repositório e do idioma visível."""

from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_arquivos_obrigatorios():
    obrigatorios = [
        "README.md",
        "CLAUDE.md",
        "LICENSE",
        "pyproject.toml",
        ".env.example",
        ".github/workflows/ci.yml",
        "src/explainable_credit_lab/dados.py",
        "src/explainable_credit_lab/modelo.py",
        "src/explainable_credit_lab/explicabilidade.py",
        "src/explainable_credit_lab/equidade.py",
        "src/explainable_credit_lab/governanca.py",
        "src/explainable_credit_lab/parecer.py",
        "src/explainable_credit_lab/painel.py",
        "src/explainable_credit_lab/cli.py",
        ".claude/hooks/verificar_segredos.py",
        ".claude/hooks/verificar_comandos.py",
        ".claude/commands/gerar-dados.md",
    ]
    for relativo in obrigatorios:
        assert (RAIZ / relativo).is_file(), relativo


def test_readme_usa_url_final_e_nao_cita_banco_real():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert "https://github.com/patriciotavares/explainable-credit-lab.git" in readme
    assert "<url-do-repositorio>" not in readme
    texto = readme.lower()
    assert "caixa econômica" not in texto
    assert "caixa economica" not in texto
    assert "dados sintéticos" in texto or "dados sinteticos" in texto


def test_licenca_mit():
    licenca = (RAIZ / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in licenca
    assert "Patrício Tavares" in licenca
    assert "2026" in licenca


def test_painel_tem_quatro_abas_em_portugues():
    painel = (RAIZ / "src" / "explainable_credit_lab" / "painel.py").read_text(encoding="utf-8")
    for aba in (
        "Visão Geral da Carteira",
        "Simulador de Proposta (XAI)",
        "Auditoria de Equidade",
        "Model Card e Governança",
    ):
        assert aba in painel
    for ingles in ("Overview", "Download report", "Feature importance"):
        assert ingles not in painel
