"""Formatação de números no padrão brasileiro."""

from __future__ import annotations


def formatar_numero(valor: float, casas: int = 2) -> str:
    """Formata número com vírgula decimal e ponto de milhar."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_percentual(valor: float, casas: int = 1) -> str:
    """Formata fração 0-1 como percentual brasileiro, por exemplo 12,5%."""
    return f"{formatar_numero(valor * 100, casas)}%"


def formatar_percentual_pontos(valor: float, casas: int = 1) -> str:
    """Formata um percentual já em pontos, por exemplo 12,5."""
    return f"{formatar_numero(valor, casas)}%"


def formatar_reais(valor: float, casas: int = 0) -> str:
    """Formata valor monetário, por exemplo R$ 15.000."""
    return f"R$ {formatar_numero(valor, casas)}"


def formatar_pd(valor: float) -> str:
    """Formata probabilidade de inadimplência com duas casas percentuais."""
    return formatar_percentual(valor, 2)
