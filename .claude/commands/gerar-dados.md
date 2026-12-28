---
description: Gera a carteira sintética de propostas de crédito PF
argument-hint: [quantidade]
allowed-tools: Read, Bash
---

Gere a base sintética do laboratório. Não use dado real de cliente e não cite instituição financeira real.

Quantidade pedida: $ARGUMENTS

## Tarefa

1. Confirme que o repositório usa apenas dados sintéticos.
2. Execute `python -m explainable_credit_lab gerar-dados`.
3. Se uma quantidade for informada, use `--quantidade`.
4. Mostre o caminho `dados/amostra_propostas.csv`, a semente e a taxa de inadimplência.
5. Lembre que faixa etária e região existem só para auditoria de equidade.

## Regras

- Português brasileiro.
- Semente padrão 42, salvo pedido explícito.
- Não invente CPF, conta ou proposta real.
