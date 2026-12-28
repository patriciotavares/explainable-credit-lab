#!/usr/bin/env bash
# Encaminha o evento do Claude Code para o guarda de comandos perigosos.

set -euo pipefail

RAIZ_PROJETO="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
SCRIPT_PYTHON="${RAIZ_PROJETO}/.claude/hooks/verificar_comandos.py"

if [[ ! -f "${SCRIPT_PYTHON}" ]]; then
  echo "Hook de comandos perigosos não encontrado em ${SCRIPT_PYTHON}." >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 é necessário para executar o hook verificar_comandos." >&2
  exit 1
fi

exec python3 "${SCRIPT_PYTHON}" --hook
