#!/usr/bin/env python3
"""Valida arquivos obrigatórios, URL final e ausência de banco real no README."""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

OBRIGATORIOS = [
    "README.md",
    "CLAUDE.md",
    "LICENSE",
    "pyproject.toml",
    ".env.example",
    ".claude/settings.json",
    ".claude/hooks/verificar-segredos.sh",
    ".claude/hooks/verificar_segredos.py",
    ".claude/hooks/verificar-comandos.sh",
    ".claude/hooks/verificar_comandos.py",
    "dados/exemplo_proposta.json",
    "src/explainable_credit_lab/cli.py",
    "src/explainable_credit_lab/painel.py",
    ".github/workflows/ci.yml",
]


def main() -> int:
    erros: list[str] = []
    for relativo in OBRIGATORIOS:
        if not (RAIZ / relativo).is_file():
            erros.append(f"Arquivo obrigatório ausente: {relativo}")

    caminho_readme = RAIZ / "README.md"
    readme = caminho_readme.read_text(encoding="utf-8") if caminho_readme.is_file() else ""
    if "https://github.com/patriciotavares/explainable-credit-lab.git" not in readme:
        erros.append("O README precisa usar a URL final do repositório.")
    if "<url-do-repositorio>" in readme:
        erros.append("O README não pode manter placeholder de URL.")
    if "caixa econômica" in readme.lower() or "caixa economica" in readme.lower():
        erros.append("O README não pode citar instituição financeira real.")

    licenca = (RAIZ / "LICENSE").read_text(encoding="utf-8") if (RAIZ / "LICENSE").is_file() else ""
    if "MIT License" not in licenca:
        erros.append("A licença MIT precisa permanecer em LICENSE.")

    if erros:
        print("Validação encontrou problemas:")
        for erro in erros:
            print(f"- {erro}")
        return 1
    print("Repositório válido.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
