---
description: Treina o motor de PD, audita equidade e gera a ficha do modelo
allowed-tools: Read, Bash
---

Treine o laboratório de crédito explicável com a base sintética.

## Tarefa

1. Se `dados/amostra_propostas.csv` não existir, gere os dados.
2. Execute `python -m explainable_credit_lab treinar`.
3. Leia `artefatos/metricas.json`, `artefatos/equidade.json` e `artefatos/model_card.md`.
4. Resuma AUC-ROC, KS, Gini, Brier, taxa de aprovação e o pior semáforo de equidade.
5. Aponte limitações: dados sintéticos, atributos demográficos fora do modelo e necessidade de revisão humana.

## Regras

- Português brasileiro.
- Não trate o resultado como política de crédito real.
- Não use faixa etária ou região como preditor.
