"""Testes da CLI, da formatação brasileira e dos hooks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from explainable_credit_lab.cli import principal
from explainable_credit_lab.formato import formatar_percentual, formatar_reais

RAIZ = Path(__file__).resolve().parents[1]


def test_formato_brasileiro():
    assert formatar_reais(15000) == "R$ 15.000"
    assert formatar_percentual(0.125, 1) == "12,5%"


def test_cli_ajuda_em_portugues(capsys):
    try:
        principal(["--help"])
    except SystemExit as exc:
        assert exc.code == 0
    saida = capsys.readouterr().out
    assert "uso:" in saida
    assert "opções" in saida
    assert "gerar-dados" in saida


def test_cli_gerar_treinar_avaliar_parecer(tmp_path, monkeypatch):
    monkeypatch.chdir(RAIZ)
    assert principal(["gerar-dados"]) == 0
    assert principal(["treinar"]) == 0
    assert principal(["avaliar", "--arquivo", "dados/exemplo_proposta.json"]) == 0
    saida = tmp_path / "parecer.md"
    assert (
        principal(
            [
                "parecer",
                "--tipo",
                "proposta",
                "--arquivo",
                "dados/exemplo_proposta.json",
                "--sem-ia",
                "--saida",
                str(saida),
            ]
        )
        == 0
    )
    texto = saida.read_text(encoding="utf-8")
    assert "Parecer de crédito" in texto
    carteira = tmp_path / "carteira.md"
    assert principal(["parecer", "--tipo", "carteira", "--sem-ia", "--saida", str(carteira)]) == 0
    assert "Relatório executivo" in carteira.read_text(encoding="utf-8")


def test_hook_bloqueia_chave_e_comando_perigoso():
    evento = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "echo " + "sk-ant-" + "A1b2C3d4E5f6G7h8"},
    }
    proc = subprocess.run(
        [sys.executable, str(RAIZ / ".claude" / "hooks" / "verificar_segredos.py"), "--hook"],
        input=json.dumps(evento),
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 2

    proc_cmd = subprocess.run(
        [
            sys.executable,
            str(RAIZ / ".claude" / "hooks" / "verificar_comandos.py"),
            "--comando",
            "git push --force origin main",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc_cmd.returncode == 2


def test_hook_permite_comando_seguro():
    proc = subprocess.run(
        [
            sys.executable,
            str(RAIZ / ".claude" / "hooks" / "verificar_comandos.py"),
            "--comando",
            "python -m explainable_credit_lab treinar",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0
