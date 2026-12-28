# Dados sintéticos

Este diretório guarda apenas material fictício do laboratório.

- `amostra_propostas.csv`: carteira gerada com semente 42 e 3.000 propostas.
- `exemplo_proposta.json`: proposta didática para os comandos `avaliar` e `parecer`.
- `DICIONARIO.md`: significado de cada coluna.

Não há CPF, conta, nome ou proposta real. Faixa etária e região existem só para auditoria de equidade e não entram no modelo.

Para regenerar a amostra:

```bash
python -m explainable_credit_lab gerar-dados
```
