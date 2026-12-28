"""Geração automática da ficha do modelo (Model Card) em português."""

from __future__ import annotations

from datetime import date
from typing import Any

from explainable_credit_lab.caminhos import caminho_model_card, pasta_artefatos
from explainable_credit_lab.constantes import (
    AVISO_EDUCACIONAL,
    COLUNAS_AUDITORIA,
    COLUNAS_MODELO,
    NOME_MODELO,
    ROTULOS_ATRIBUTOS,
    SEMENTE_PADRAO,
    VERSAO_MODELO,
)
from explainable_credit_lab.equidade import carregar_equidade
from explainable_credit_lab.formato import formatar_numero, formatar_percentual
from explainable_credit_lab.modelo import carregar_metricas


def _linha_metrica(nome: str, valor: float, casas: int = 3) -> str:
    return f"| {nome} | {formatar_numero(valor, casas)} |"


def _tabela_equidade(bloco: dict[str, Any], titulo: str) -> str:
    linhas = [
        f"### {titulo}",
        "",
        f"Grupo de referência: **{bloco['grupo_referencia']}** "
        f"(taxa de aprovação {formatar_percentual(bloco['taxa_aprovacao_referencia'])}).",
        "",
        "| Grupo | Propostas | Taxa de aprovação | PD média | Falsos negativos | Impacto díspar | Semáforo |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for item in bloco["grupos"]:
        fn = item["taxa_falso_negativo"]
        fn_txt = "—" if fn is None else formatar_percentual(fn)
        linhas.append(
            "| {grupo} | {n} | {aprov} | {pd} | {fn} | {di} | {sem} |".format(
                grupo=item["grupo"],
                n=item["n"],
                aprov=formatar_percentual(item["taxa_aprovacao"]),
                pd=formatar_percentual(item["pd_media"]),
                fn=fn_txt,
                di=formatar_numero(item["razao_impacto_dispar"], 2),
                sem=item["semaforo"],
            )
        )
    linhas.append("")
    linhas.append(
        f"Pior razão neste recorte: **{formatar_numero(bloco['pior_razao'], 2)}** "
        f"({bloco['pior_grupo']}) — semáforo **{bloco['pior_semaforo']}**."
    )
    linhas.append("")
    return "\n".join(linhas)


def gerar_model_card(
    metricas_pacote: dict[str, Any] | None = None,
    equidade: dict[str, Any] | None = None,
    persistir: bool = True,
) -> str:
    """Monta a ficha técnica completa em Markdown, 100% em português."""
    if metricas_pacote is None:
        metricas_pacote = carregar_metricas()
    if equidade is None:
        equidade = carregar_equidade()

    metricas = metricas_pacote["metricas"]
    matriz = metricas["matriz_confusao"]
    atributos = ", ".join(ROTULOS_ATRIBUTOS[c] for c in COLUNAS_MODELO)
    auditoria = ", ".join(ROTULOS_ATRIBUTOS[c] for c in COLUNAS_AUDITORIA)

    texto = f"""# Ficha do modelo (Model Card)

**Nome:** {NOME_MODELO}  
**Versão:** {VERSAO_MODELO}  
**Data de geração:** {date.today().strftime("%d/%m/%Y")}  
**Semente de reprodutibilidade:** {SEMENTE_PADRAO}

{AVISO_EDUCACIONAL}

## 1. Objetivo

Estimar a probabilidade de inadimplência (PD) de propostas sintéticas de crédito para pessoa física no varejo bancário, classificar o risco em ratings de A a E e sugerir uma política educacional de decisão: Aprovar, Mesa de Crédito ou Recusar. A ficha documenta desempenho, explicabilidade e equidade para revisão humana.

## 2. Origem dos dados

- Base **100% sintética**, gerada de forma reproduzível pelo gerador interno do laboratório.
- Não há dado real de cliente, CPF, conta ou proposta verdadeira.
- Volume padrão: {metricas_pacote.get("n_propostas", "—")} propostas.
- Atributos do modelo: {atributos}.
- Atributos usados **somente na auditoria de equidade**: {auditoria}. Eles não entram no treino.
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
{_linha_metrica("AUC-ROC", metricas["auc_roc"])}
{_linha_metrica("KS (Kolmogorov-Smirnov)", metricas["ks"])}
{_linha_metrica("Gini", metricas["gini"])}
{_linha_metrica("Escore de Brier", metricas["brier"])}
| Propostas no teste | {metricas["n_teste"]} |
| Taxa de inadimplência no teste | {formatar_percentual(metricas["taxa_inadimplencia_teste"])} |
| Taxa de aprovação na carteira | {formatar_percentual(metricas_pacote["taxa_aprovacao"])} |
| PD média da carteira | {formatar_percentual(metricas_pacote["pd_media"])} |

### Matriz de confusão no limiar {formatar_numero(metricas["limiar_classificacao"], 2)}

|  | Previsto adimplente | Previsto inadimplente |
| --- | ---: | ---: |
| Observado adimplente | {matriz["verdadeiro_negativo"]} | {matriz["falso_positivo"]} |
| Observado inadimplente | {matriz["falso_negativo"]} | {matriz["verdadeiro_positivo"]} |

Na leitura de crédito, o falso negativo desta matriz é o caso em que a proposta inadimpliu e o modelo, no limiar informado, não a marcou como arriscada.

## 5. Auditoria de equidade

{equidade["regra"]}

{equidade["definicao_falso_negativo"]}

Os atributos demográficos sintéticos existem para medir diferença de resultado. Qualquer disparidade observada **não autoriza** usar faixa etária ou região como variável de decisão.

{_tabela_equidade(equidade["atributos"]["faixa_etaria"], "Faixa etária")}
{_tabela_equidade(equidade["atributos"]["regiao"], "Região")}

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
"""
    if persistir:
        pasta_artefatos().mkdir(parents=True, exist_ok=True)
        caminho_model_card().write_text(texto, encoding="utf-8")
    return texto


def carregar_model_card() -> str:
    origem = caminho_model_card()
    if not origem.is_file():
        return gerar_model_card(persistir=True)
    return origem.read_text(encoding="utf-8")
