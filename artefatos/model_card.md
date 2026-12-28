# Ficha do modelo (Model Card)

**Nome:** Motor de probabilidade de inadimplência — varejo PF sintético  
**Versão:** 0.1.0  
**Data de geração:** 28/12/2026  
**Semente de reprodutibilidade:** 42

Este laboratório é educacional. Usa exclusivamente dados sintéticos, não representa política de crédito de instituição real e não substitui análise humana, parecer jurídico nem decisão de concessão.

## 1. Objetivo

Estimar a probabilidade de inadimplência (PD) de propostas sintéticas de crédito para pessoa física no varejo bancário, classificar o risco em ratings de A a E e sugerir uma política educacional de decisão: Aprovar, Mesa de Crédito ou Recusar. A ficha documenta desempenho, explicabilidade e equidade para revisão humana.

## 2. Origem dos dados

- Base **100% sintética**, gerada de forma reproduzível pelo gerador interno do laboratório.
- Não há dado real de cliente, CPF, conta ou proposta verdadeira.
- Volume padrão: 3000 propostas.
- Atributos do modelo: Renda mensal, Comprometimento de renda, Valor solicitado, Prazo em meses, Tempo de relacionamento, Atrasos nos últimos 12 meses, Escore externo, Possui garantia.
- Atributos usados **somente na auditoria de equidade**: Faixa etária, Região. Eles não entram no treino.
- O alvo `inadimplente` é sorteado a partir de uma relação econômica sintética: maior comprometimento de renda, mais atrasos, menor escore externo, prazo longo e valor alto elevam o risco; tempo de relacionamento e garantia reduzem o risco.

## 3. Arquitetura do modelo

- Família: classificador de árvores impulsionadas, treinado com a biblioteca scikit-learn.
- Saída: probabilidade de inadimplência entre 0 e 1.
- Explicabilidade individual: valores SHAP, com nomes técnicos traduzidos para rótulos de negócio.
- Separação treino/teste estratificada (70%/30%) com semente fixa.
- Rating: A (PD < 6%), B (6% a 12%), C (12% a 20%), D (20% a 32%), E (PD ≥ 32%).
- Política: A e B → Aprovar; C → Mesa de Crédito; D e E → Recusar.

## 4. Métricas de desempenho

Calculadas no conjunto de teste sintético.

| Métrica | Valor |
| --- | ---: |
| AUC-ROC | 0,726 |
| KS (Kolmogorov-Smirnov) | 0,363 |
| Gini | 0,451 |
| Escore de Brier | 0,115 |
| Propostas no teste | 900 |
| Taxa de inadimplência no teste | 14,7% |
| Taxa de aprovação na carteira | 60,8% |
| PD média da carteira | 14,7% |

### Matriz de confusão no limiar 0,20

|  | Previsto adimplente | Previsto inadimplente |
| --- | ---: | ---: |
| Observado adimplente | 612 | 156 |
| Observado inadimplente | 65 | 67 |

Na leitura de crédito, o falso negativo desta matriz é o caso em que a proposta inadimpliu e o modelo, no limiar informado, não a marcou como arriscada.

## 5. Auditoria de equidade

Razão de impacto díspar = taxa de aprovação do grupo / taxa do grupo com maior aprovação. Semáforo: Adequado se ≥ 0,80; Atenção se 0,70–0,79; Alerta se < 0,70.

Entre as propostas que de fato inadimpliram, percentual aprovado automaticamente pela política. Mede risco de crédito mal capturado.

Os atributos demográficos sintéticos existem para medir diferença de resultado. Qualquer disparidade observada **não autoriza** usar faixa etária ou região como variável de decisão.

### Faixa etária

Grupo de referência: **45-59** (taxa de aprovação 65,4%).

| Grupo | Propostas | Taxa de aprovação | PD média | Falsos negativos | Impacto díspar | Semáforo |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 18-24 | 362 | 47,2% | 19,7% | 17,3% | 0,72 | Atenção |
| 25-34 | 879 | 58,7% | 15,2% | 16,9% | 0,90 | Adequado |
| 35-44 | 784 | 64,0% | 13,5% | 24,5% | 0,98 | Adequado |
| 45-59 | 654 | 65,4% | 13,4% | 17,7% | 1,00 | Adequado |
| 60+ | 321 | 64,8% | 13,6% | 22,5% | 0,99 | Adequado |

Pior razão neste recorte: **0,72** (18-24) — semáforo **Atenção**.

### Região

Grupo de referência: **Sul** (taxa de aprovação 69,6%).

| Grupo | Propostas | Taxa de aprovação | PD média | Falsos negativos | Impacto díspar | Semáforo |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Centro-Oeste | 288 | 60,8% | 14,9% | 23,8% | 0,87 | Adequado |
| Nordeste | 685 | 48,3% | 18,2% | 15,6% | 0,69 | Alerta |
| Norte | 252 | 46,8% | 19,0% | 12,2% | 0,67 | Alerta |
| Sudeste | 1255 | 66,9% | 12,9% | 22,1% | 0,96 | Adequado |
| Sul | 520 | 69,6% | 12,4% | 23,4% | 1,00 | Adequado |

Pior razão neste recorte: **0,67** (Norte) — semáforo **Alerta**.


## 6. Limitações conhecidas

- Os dados são sintéticos: o desempenho **não** estima risco de uma carteira real.
- A relação geradora é simplificada e não cobre choques macroeconômicos, fraude ou mudança de política.
- SHAP explica a contribuição local no modelo treinado; não prova causalidade.
- A regra dos 80% é um sinal de alerta educacional, não um teste jurídico conclusivo.
- A política de rating é fixa e didática; não replica alçada, preço nem garantia real.
- Não há monitoramento em produção nesta versão 0.1.

## 7. Plano de monitoramento e governança

1. Recalcular AUC-ROC, KS, Gini e Brier a cada nova safra sintética ou, em uso futuro, a cada safra real autorizada.
2. Acompanhar estabilidade da PD média, da taxa de aprovação e da mistura de ratings.
3. Repetir a auditoria de impacto díspar por faixa etária e região, com o mesmo semáforo.
4. Registrar versão do modelo, semente, limiar, decisão e principais fatores SHAP de cada parecer.
5. Encaminhar rating C à mesa humana e manter canal de contestação para recusas.
6. Impedir o uso de atributos demográficos como preditores.
7. Revisar esta ficha sempre que o gerador, o modelo ou a política mudarem.
8. Não enviar dado pessoal a serviço externo de IA; o enriquecimento narrativo, quando existir, deve usar só o parecer já agregado.

## 8. Uso pretendido e uso indevido

**Uso pretendido:** estudo de crédito explicável, demonstração de Model Card, laboratório de equidade e portfólio técnico.

**Uso indevido:** decidir crédito real, ranquear pessoas, substituir política de uma instituição ou tratar o resultado como recomendação financeira.

---

*Documento gerado automaticamente pelo Laboratório de Crédito Explicável. Conteúdo educacional.*
