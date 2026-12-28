# explainable-credit-lab

Laboratório educacional de análise de crédito explicável (XAI) e governança de IA para varejo bancário. A versão 0.1 gera uma carteira sintética de propostas de pessoa física, estima a probabilidade de inadimplência, explica cada decisão com SHAP, audita equidade e produz Model Card e parecer em português.

Este é um projeto de portfólio de Patrício Tavares. O conteúdo é educacional. Não decide crédito real, não usa base de cliente e não substitui análise humana.

> **Aviso.** Todos os números vêm de dados sintéticos reproduzíveis. O laboratório não representa política de crédito de instituição real.

## O que a versão 0.1 faz

- Gera 3.000 propostas fictícias com semente fixa e grava `dados/amostra_propostas.csv`.
- Treina um classificador de probabilidade de inadimplência com scikit-learn.
- Calcula AUC-ROC, KS, Gini, escore de Brier, matriz de confusão, rating de A a E e a política Aprovar / Mesa de Crédito / Recusar.
- Explica cada proposta com SHAP, traduzindo os atributos para rótulos de negócio.
- Audita taxa de aprovação, PD média, falsos negativos e razão de impacto díspar por faixa etária e região, com o semáforo da regra dos 80%.
- Gera Model Card e parecer em Markdown, 100% offline. A chave de IA é opcional.
- Oferece CLI e painel Streamlit em português brasileiro.

Faixa etária e região **não entram** no modelo. Elas existem só para a auditoria de equidade.

## Instalação

Pré-requisitos: Python 3.10 ou superior e Git.

```bash
git clone https://github.com/patriciotavares/explainable-credit-lab.git
cd explainable-credit-lab
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Copie `.env.example` para `.env` somente se for usar uma chave de IA. Sem chave, o parecer continua saindo.

## Como usar a linha de comando

```bash
python -m explainable_credit_lab gerar-dados
python -m explainable_credit_lab treinar
python -m explainable_credit_lab avaliar --arquivo dados/exemplo_proposta.json
python -m explainable_credit_lab parecer --tipo proposta --arquivo dados/exemplo_proposta.json --sem-ia
python -m explainable_credit_lab parecer --tipo carteira --sem-ia
```

Para avaliar pelos campos da proposta:

```bash
python -m explainable_credit_lab avaliar \
  --renda-mensal 6500 \
  --comprometimento-renda 0.32 \
  --valor-solicitado 18000 \
  --prazo-meses 24 \
  --tempo-relacionamento-meses 36 \
  --atrasos-12m 0 \
  --score-externo 680 \
  --possui-garantia 0
```

## Como abrir o painel

```bash
python -m explainable_credit_lab painel
```

O painel sobe em [http://127.0.0.1:8501](http://127.0.0.1:8501) com quatro abas:

1. Visão Geral da Carteira
2. Simulador de Proposta (XAI)
3. Auditoria de Equidade
4. Model Card e Governança

Valores monetários aparecem no formato `R$ 15.000`. Percentuais usam vírgula decimal.

## Política educacional

| Rating | PD | Decisão |
| --- | --- | --- |
| A | abaixo de 6% | Aprovar |
| B | 6% a 12% | Aprovar |
| C | 12% a 20% | Mesa de Crédito |
| D | 20% a 32% | Recusar |
| E | 32% ou mais | Recusar |

## Semáforo de equidade

A razão de impacto díspar é a taxa de aprovação do grupo dividida pela taxa do grupo com maior aprovação.

| Razão | Semáforo |
| --- | --- |
| 0,80 ou mais | Adequado |
| 0,70 a 0,79 | Atenção |
| abaixo de 0,70 | Alerta |

## Dados sintéticos

A geração está em `src/explainable_credit_lab/dados.py`. A semente padrão é 42. O dicionário das colunas está em `dados/DICIONARIO.md`.

O alvo `inadimplente` segue uma relação econômica didática: maior comprometimento de renda, mais atrasos, menor escore externo, prazo longo e valor alto elevam o risco; tempo de relacionamento e garantia reduzem o risco.

## Parecer com IA opcional

Se `ANTHROPIC_API_KEY` ou `OPENAI_API_KEY` estiver definida, o parecer pode receber uma narrativa complementar. Se a chave faltar ou a chamada falhar, permanece o texto determinístico. Os testes não precisam de chave e não dependem da rede.

## Kit de segurança

- `CLAUDE.md`: regras de governança de IA para crédito sintético.
- `.claude/commands/`: comandos para gerar dados, treinar, avaliar, emitir parecer e revisar equidade.
- `.claude/hooks/verificar-segredos.sh`: bloqueia chave de API, `.env` e documento válido sem marcação sintética.
- `.claude/hooks/verificar-comandos.sh`: bloqueia comandos destrutivos.

## Testes

```bash
ruff check src tests scripts .claude/hooks
pytest
python scripts/validar_repo.py
```

## Limitações da versão 0.1

- Os dados são sintéticos e não estimam risco de carteira real.
- A política de rating é fixa e didática.
- SHAP explica o modelo treinado; não prova causalidade.
- A regra dos 80% é um alerta educacional, não um teste jurídico.
- Não há monitoramento em produção.

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).

O conteúdo é educacional e não é recomendação de crédito nem parecer jurídico.
