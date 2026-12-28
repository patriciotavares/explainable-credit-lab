"""Constantes de negócio, rótulos em português e política de decisão."""

from __future__ import annotations

SEMENTE_PADRAO = 42
N_PROPOSTAS_PADRAO = 3000
VERSAO_MODELO = "0.1.0"
NOME_MODELO = "Motor de probabilidade de inadimplência — varejo PF sintético"

COLUNAS_MODELO = (
    "renda_mensal",
    "comprometimento_renda",
    "valor_solicitado",
    "prazo_meses",
    "tempo_relacionamento_meses",
    "atrasos_12m",
    "score_externo",
    "possui_garantia",
)

COLUNAS_AUDITORIA = ("faixa_etaria", "regiao")
COLUNA_ALVO = "inadimplente"
COLUNA_ID = "id_proposta"

FAIXAS_ETARIAS = ("18-24", "25-34", "35-44", "45-59", "60+")
REGIOES = ("Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul")
PRAZOS_MESES = (6, 12, 18, 24, 36, 48, 60)

ROTULOS_ATRIBUTOS = {
    "renda_mensal": "Renda mensal",
    "comprometimento_renda": "Comprometimento de renda",
    "valor_solicitado": "Valor solicitado",
    "prazo_meses": "Prazo em meses",
    "tempo_relacionamento_meses": "Tempo de relacionamento",
    "atrasos_12m": "Atrasos nos últimos 12 meses",
    "score_externo": "Escore externo",
    "possui_garantia": "Possui garantia",
    "faixa_etaria": "Faixa etária",
    "regiao": "Região",
    "inadimplente": "Inadimplente",
    "id_proposta": "Identificador da proposta",
}

# Faixas de rating pela probabilidade de inadimplência (PD).
FAIXAS_RATING = (
    ("A", 0.00, 0.06),
    ("B", 0.06, 0.12),
    ("C", 0.12, 0.20),
    ("D", 0.20, 0.32),
    ("E", 0.32, 1.01),
)

DECISAO_POR_RATING = {
    "A": "Aprovar",
    "B": "Aprovar",
    "C": "Mesa de Crédito",
    "D": "Recusar",
    "E": "Recusar",
}

LIMIAR_CLASSIFICACAO = 0.20  # alinhado ao início do rating D / recusa

SEMAFORO_ADEQUADO = 0.80
SEMAFORO_ATENCAO = 0.70

AVISO_EDUCACIONAL = (
    "Este laboratório é educacional. Usa exclusivamente dados sintéticos, "
    "não representa política de crédito de instituição real e não substitui "
    "análise humana, parecer jurídico nem decisão de concessão."
)

AVISO_DECISAO_AUTOMATIZADA = (
    "A decisão sugerida é uma simulação de política. Em um fluxo real, "
    "recusas e casos de mesa exigiriam revisão humana e canal de contestação."
)
