# CLAUDE.md — explainable-credit-lab

Este arquivo adapta o template de governança de IA aplicada a finanças do repositório [claude-fin-workflows](https://github.com/patriciotavares/claude-fin-workflows) a este laboratório.

## Idioma

Toda contribuição, documentação, comentário de código, mensagem de commit e texto gerado deve estar em português brasileiro.

## Objetivo do projeto

Demonstrar um laboratório educacional de crédito explicável: dados sintéticos, probabilidade de inadimplência, SHAP, auditoria de equidade, Model Card e parecer. O projeto é material de portfólio. Não decide crédito real e não processa dado de cliente.

## Dados permitidos

- Carteira 100% sintética gerada por `src/explainable_credit_lab/dados.py` com semente fixa.
- Amostra versionada em `dados/amostra_propostas.csv`.
- Proposta de exemplo em `dados/exemplo_proposta.json`.

## Dados proibidos

- Base interna de qualquer instituição financeira.
- CPF, conta, renda identificável, proposta real ou planilha de cliente.
- Dado pessoal enviado a API externa de modelo.

Se o usuário enviar amostra real, recuse o processamento, peça a exclusão e ofereça o schema sintético.

## Regras de modelagem

- Atributos do modelo: renda, comprometimento de renda, valor, prazo, relacionamento, atrasos, escore externo e garantia.
- `faixa_etaria` e `regiao` existem só para auditoria de equidade.
- Toda avaliação individual deve poder mostrar PD, rating, decisão e fatores SHAP em português.
- A política Aprovar / Mesa de Crédito / Recusar é didática e exige supervisão humana em uso real.

## Equidade e governança

- Calcule taxa de aprovação, PD média, falsos negativos e razão de impacto díspar.
- Semáforo: Adequado se ≥ 0,80; Atenção se 0,70–0,79; Alerta se < 0,70.
- Mantenha a ficha do modelo em Markdown, 100% em português.
- Não emita parecer jurídico de LGPD. Aponte lacunas e recomende validação com jurídico/DPO.

## Hook de segurança

Os hooks `.claude/hooks/verificar-segredos.sh` e `.claude/hooks/verificar-comandos.sh` devem permanecer ativos. O primeiro bloqueia chave de API, `.env`, CPF/CNPJ válido sem marcação sintética e outros segredos. O segundo bloqueia comandos destrutivos.

## Como trabalhar neste repositório

- Preserve a licença MIT em `LICENSE`.
- Antes de encerrar, rode `ruff check` e `pytest`.
- A CLI oficial é `python -m explainable_credit_lab`.
- Não invente métrica. Se o artefato faltar, treine de novo.

## Comandos disponíveis

- `/gerar-dados` — gera a carteira sintética.
- `/treinar-modelo` — treina, audita e gera a ficha.
- `/avaliar-proposta` — avalia uma proposta com SHAP.
- `/gerar-parecer` — exporta parecer em Markdown.
- `/revisar-equidade` — revisa equidade e governança.

## O que este repositório não é

- Não é motor de concessão de crédito.
- Não é parecer jurídico.
- Não é canal para dado confidencial.
