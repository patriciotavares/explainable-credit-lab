#!/usr/bin/env python3
"""Hook de segurança: bloqueia comandos destrutivos ou de alto risco.

Lê o JSON do evento PreToolUse em stdin. Também aceita --comando na linha
de comando. Código 2 bloqueia a operação, no padrão do Claude Code.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass

CODIGO_BLOQUEIO = 2
CODIGO_OK = 0

PADROES = (
    (
        "apagamento_amplo",
        re.compile(r"(?i)\brm\s+(-[a-zA-Z]*r[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r)\b.*\s(/|~|\$HOME|\.\.)"),
        "Comando de apagamento recursivo amplo bloqueado.",
    ),
    (
        "force_push",
        re.compile(r"(?i)\bgit\s+push\b[^\n]*\s(--force|-f|--force-with-lease)\b"),
        "Push forçado bloqueado. Histórico remoto não deve ser reescrito pelo agente.",
    ),
    (
        "reset_duro",
        re.compile(r"(?i)\bgit\s+reset\s+--hard\b"),
        "git reset --hard bloqueado para evitar perda irreversível de trabalho.",
    ),
    (
        "limpeza_git",
        re.compile(r"(?i)\bgit\s+clean\s+-[a-zA-Z]*f"),
        "git clean forçado bloqueado.",
    ),
    (
        "pipe_remoto",
        re.compile(r"(?i)\b(curl|wget)\b[^\n]*\|\s*(ba)?sh\b"),
        "Download remoto canalizado para o shell foi bloqueado.",
    ),
    (
        "disco",
        re.compile(r"(?i)\b(mkfs|dd\s+if=)\b"),
        "Comando de baixo nível em disco bloqueado.",
    ),
    (
        "permissao_aberta",
        re.compile(r"(?i)\bchmod\s+(-R\s+)?777\b"),
        "chmod 777 bloqueado.",
    ),
    (
        "fork_bomb",
        re.compile(r":\(\)\s*\{\s*:\|:&\s*\};:"),
        "Padrão de fork bomb bloqueado.",
    ),
    (
        "sudo",
        re.compile(r"(?i)(^|[;&|]\s*)sudo\b"),
        "Uso de sudo bloqueado neste laboratório.",
    ),
)


@dataclass(frozen=True)
class Achado:
    categoria: str
    mensagem: str
    trecho: str


def varrer_comando(comando: str) -> list[Achado]:
    if not comando:
        return []
    achados: list[Achado] = []
    for categoria, padrao, mensagem in PADROES:
        if padrao.search(comando):
            trecho = comando.strip().replace("\n", " ")
            if len(trecho) > 80:
                trecho = trecho[:77] + "..."
            achados.append(Achado(categoria, mensagem, trecho))
    return achados


def analisar_evento(evento: dict) -> list[Achado]:
    tool_input = evento.get("tool_input") or {}
    comando = ""
    if isinstance(tool_input, dict) and isinstance(tool_input.get("command"), str):
        comando = tool_input["command"]
    return varrer_comando(comando)


def formatar_relatorio(achados: list[Achado]) -> str:
    linhas = [
        "Bloqueio de segurança: comando perigoso detectado.",
        "O hook verificar_comandos interrompeu a operação. Revise os itens abaixo:",
    ]
    for indice, achado in enumerate(achados, start=1):
        linhas.append(f"{indice}. [{achado.categoria}] {achado.mensagem}")
        linhas.append(f"   Trecho: {achado.trecho}")
    linhas.append("Ação recomendada: use um comando explícito, local e reversível.")
    return "\n".join(linhas)


def _emitir_bloqueio(achados: list[Achado]) -> None:
    relatorio = formatar_relatorio(achados)
    print(relatorio, file=sys.stderr)
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": relatorio,
            }
        },
        sys.stdout,
        ensure_ascii=False,
    )
    sys.stdout.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bloqueia comandos perigosos no Claude Code.")
    parser.add_argument("--comando", help="Comando avulso a inspecionar.")
    parser.add_argument("--hook", action="store_true", help="Lê o JSON do Claude Code em stdin.")
    args = parser.parse_args(argv)

    if args.comando:
        achados = varrer_comando(args.comando)
        if achados:
            print(formatar_relatorio(achados), file=sys.stderr)
            return CODIGO_BLOQUEIO
        print("Nenhum comando perigoso encontrado.")
        return CODIGO_OK

    bruto = "" if sys.stdin.isatty() else sys.stdin.read()
    if not bruto.strip():
        if args.hook:
            print("Hook sem payload JSON em stdin.", file=sys.stderr)
            return 1
        parser.print_help()
        return 1
    try:
        evento = json.loads(bruto)
    except json.JSONDecodeError as exc:
        print(f"JSON de hook inválido: {exc}", file=sys.stderr)
        return 1
    if not isinstance(evento, dict):
        print("O payload do hook precisa ser um objeto JSON.", file=sys.stderr)
        return 1
    achados = analisar_evento(evento)
    if achados:
        _emitir_bloqueio(achados)
        return CODIGO_BLOQUEIO
    return CODIGO_OK


if __name__ == "__main__":
    sys.exit(main())
