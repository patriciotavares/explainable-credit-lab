---
description: Avalia uma proposta sintética com PD, rating, decisão e SHAP
argument-hint: [arquivo-json]
allowed-tools: Read, Bash
---

Avalie uma proposta de crédito sintética e explique o resultado.

Alvo: $ARGUMENTS

## Tarefa

1. Garanta que o modelo esteja treinado.
2. Se houver arquivo, execute `python -m explainable_credit_lab avaliar --arquivo <arquivo>`.
3. Sem arquivo, use `dados/exemplo_proposta.json`.
4. Explique PD, rating, decisão e os fatores que aumentaram ou reduziram o risco.
5. Deixe claro que faixa etária e região não entram no cálculo.

## Regras

- Português brasileiro.
- Não invente número que o comando não tenha devolvido.
- Inclua o aviso educacional.
