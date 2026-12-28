---
description: Exporta parecer individual ou relatório executivo da carteira
argument-hint: [proposta|carteira]
allowed-tools: Read, Bash
---

Gere o parecer em Markdown do laboratório.

Tipo: $ARGUMENTS

## Tarefa

1. Se o tipo for `carteira`, execute `python -m explainable_credit_lab parecer --tipo carteira --sem-ia`.
2. Caso contrário, execute `python -m explainable_credit_lab parecer --tipo proposta --arquivo dados/exemplo_proposta.json --sem-ia`.
3. Leia o arquivo gravado em `saidas/` e resuma o conteúdo.
4. A chave de IA é opcional. Sem chave, o texto determinístico já é a entrega oficial.

## Regras

- Português brasileiro.
- Não envie dado pessoal a serviço externo.
- Mantenha o aviso de que o parecer é educacional.
