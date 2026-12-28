"""Painel interativo do laboratório de crédito explicável."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from explainable_credit_lab.constantes import (
    AVISO_DECISAO_AUTOMATIZADA,
    AVISO_EDUCACIONAL,
    FAIXAS_ETARIAS,
    PRAZOS_MESES,
    REGIOES,
)
from explainable_credit_lab.equidade import auditar_carteira, carregar_equidade
from explainable_credit_lab.explicabilidade import explicar_proposta
from explainable_credit_lab.formato import (
    formatar_numero,
    formatar_pd,
    formatar_percentual,
)
from explainable_credit_lab.governanca import carregar_model_card, gerar_model_card
from explainable_credit_lab.modelo import avaliar_proposta, garantir_artefatos
from explainable_credit_lab.parecer import montar_parecer_proposta
from explainable_credit_lab.pipeline import executar_treino

CORES_SEMAFORO = {"Adequado": "#1b7f4e", "Atenção": "#b8860b", "Alerta": "#b42318"}
CORES_DECISAO = {
    "Aprovar": "#1b7f4e",
    "Mesa de Crédito": "#b8860b",
    "Recusar": "#b42318",
}


def _expressao_eixo_valor(casas: int) -> str:
    return (
        "replace(replace(replace(format(datum.value, ',."
        + str(casas)
        + "f'), ',', 'X'), '.', ','), 'X', '.')"
    )


def _eixo_fracao(titulo: str) -> alt.Axis:
    """Eixo 0–1 com marcas espaçadas, para evitar rótulos repetidos."""
    return alt.Axis(
        title=titulo,
        values=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        labelExpr=_expressao_eixo_valor(1),
    )


def _injetar_estilo() -> None:
    st.markdown(
        """
        <style>
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header {visibility: hidden;}
        [data-testid="stToolbar"] {display: none;}
        [data-testid="stDecoration"] {display: none;}
        [data-testid="stStatusWidget"] {display: none;}
        .stDeployButton {display: none;}
        .block-container {padding-top: 0.8rem; padding-bottom: 1.2rem;}
        h1 {font-size: 1.7rem !important; margin-bottom: 0.2rem !important;}
        div[data-testid="stAlert"] {padding-top: 0.45rem; padding-bottom: 0.45rem;}
        div[data-testid="stMetric"] {
            background: #f7f5f1;
            border: 1px solid #e4ddd2;
            border-radius: 12px;
            padding: 10px 12px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner="Preparando o laboratório com dados sintéticos...")
def _carregar_laboratorio() -> dict:
    try:
        artefatos = garantir_artefatos()
        try:
            equidade = carregar_equidade()
        except FileNotFoundError:
            equidade = auditar_carteira(artefatos["carteira_escorada"], persistir=True)
        try:
            ficha = carregar_model_card()
        except Exception:
            ficha = gerar_model_card(persistir=True)
        return {**artefatos, "equidade": equidade, "model_card": ficha}
    except FileNotFoundError:
        resultado = executar_treino()
        return {
            "pacote": resultado["treino"]["pacote"],
            "metricas": resultado["metricas"],
            "carteira_escorada": resultado["treino"]["carteira_escorada"],
            "curvas": resultado["treino"]["curvas"],
            "equidade": resultado["equidade"],
            "model_card": resultado["model_card"],
        }


def _grafico_roc(curvas: dict) -> alt.Chart:
    tabela = pd.DataFrame(
        {
            "Taxa de falsos positivos": curvas["roc"]["taxa_falso_positivo"],
            "Taxa de verdadeiros positivos": curvas["roc"]["taxa_verdadeiro_positivo"],
        }
    )
    diagonal = pd.DataFrame(
        {"Taxa de falsos positivos": [0.0, 1.0], "Taxa de verdadeiros positivos": [0.0, 1.0]}
    )
    linha = (
        alt.Chart(tabela)
        .mark_line(color="#1f4e79", strokeWidth=2.5)
        .encode(
            x=alt.X(
                "Taxa de falsos positivos:Q",
                scale=alt.Scale(domain=[0, 1]),
                axis=_eixo_fracao("Taxa de falsos positivos"),
            ),
            y=alt.Y(
                "Taxa de verdadeiros positivos:Q",
                scale=alt.Scale(domain=[0, 1]),
                axis=_eixo_fracao("Verdadeiros positivos"),
            ),
            tooltip=[
                alt.Tooltip("Taxa de falsos positivos:Q", format=".2f", title="Falsos positivos"),
                alt.Tooltip(
                    "Taxa de verdadeiros positivos:Q", format=".2f", title="Verdadeiros positivos"
                ),
            ],
        )
    )
    base = (
        alt.Chart(diagonal)
        .mark_line(color="#9aa3ad", strokeDash=[4, 4])
        .encode(x="Taxa de falsos positivos:Q", y="Taxa de verdadeiros positivos:Q")
    )
    return (base + linha).properties(
        height=175, padding={"left": 8, "right": 8, "top": 4, "bottom": 4}
    )


def _grafico_ks(curvas: dict) -> alt.Chart:
    tabela = pd.DataFrame(
        {
            "Percentil da carteira": curvas["ks"]["percentil"] + curvas["ks"]["percentil"],
            "Distribuição acumulada": curvas["ks"]["acumulado_inadimplentes"]
            + curvas["ks"]["acumulado_adimplentes"],
            "Grupo": ["Inadimplentes"] * len(curvas["ks"]["percentil"])
            + ["Adimplentes"] * len(curvas["ks"]["percentil"]),
        }
    )
    return (
        alt.Chart(tabela)
        .mark_line(strokeWidth=2.5)
        .encode(
            x=alt.X(
                "Percentil da carteira:Q",
                scale=alt.Scale(domain=[0, 1]),
                axis=_eixo_fracao("Percentil da carteira"),
            ),
            y=alt.Y(
                "Distribuição acumulada:Q",
                scale=alt.Scale(domain=[0, 1]),
                axis=_eixo_fracao("Acumulado"),
            ),
            color=alt.Color(
                "Grupo:N",
                title="Grupo",
                scale=alt.Scale(
                    domain=["Inadimplentes", "Adimplentes"],
                    range=["#b42318", "#1f4e79"],
                ),
            ),
            tooltip=["Grupo:N", "Percentil da carteira:Q", "Distribuição acumulada:Q"],
        )
        .properties(height=175, padding={"left": 8, "right": 8, "top": 4, "bottom": 4})
    )


def _grafico_rating(carteira: pd.DataFrame) -> alt.Chart:
    contagem = (
        carteira["rating"]
        .value_counts()
        .reindex(["A", "B", "C", "D", "E"], fill_value=0)
        .reset_index()
    )
    contagem.columns = ["Rating", "Propostas"]
    return (
        alt.Chart(contagem)
        .mark_bar(color="#1f4e79")
        .encode(
            x=alt.X(
                "Rating:N",
                title="Faixa de rating",
                sort=["A", "B", "C", "D", "E"],
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y("Propostas:Q", title="Propostas", axis=alt.Axis(titlePadding=8)),
            tooltip=["Rating:N", "Propostas:Q"],
        )
        .properties(height=165, padding={"left": 8, "right": 8, "top": 4, "bottom": 4})
    )


def _grafico_shap(explicacao: dict) -> alt.Chart:
    linhas = []
    for item in explicacao["fatores"]:
        linhas.append(
            {
                "Fator": item["rotulo"],
                "Contribuição": item["contribuicao"],
                "Efeito": "Aumenta o risco" if item["contribuicao"] > 0 else "Reduz o risco",
                "Contribuição formatada": formatar_numero(item["contribuicao"], 3),
            }
        )
    tabela = pd.DataFrame(linhas)
    ordem = list(tabela.sort_values("Contribuição")["Fator"])
    return (
        alt.Chart(tabela)
        .mark_bar()
        .encode(
            y=alt.Y(
                "Fator:N",
                sort=ordem,
                title="Fator",
                axis=alt.Axis(labelLimit=260, labelOverlap=False),
            ),
            x=alt.X(
                "Contribuição:Q",
                title="Contribuição para o risco",
                axis=alt.Axis(labelExpr=_expressao_eixo_valor(2)),
            ),
            color=alt.Color(
                "Efeito:N",
                title="Efeito",
                scale=alt.Scale(
                    domain=["Aumenta o risco", "Reduz o risco"],
                    range=["#b42318", "#1b7f4e"],
                ),
            ),
            tooltip=[
                alt.Tooltip("Fator:N", title="Fator"),
                alt.Tooltip("Contribuição formatada:N", title="Contribuição"),
                alt.Tooltip("Efeito:N", title="Efeito"),
            ],
        )
        .properties(height=340)
    )


def _grafico_aprovacao(bloco: dict) -> alt.Chart:
    tabela = pd.DataFrame(
        [
            {
                "Grupo": item["grupo"],
                "Taxa de aprovação": item["taxa_aprovacao"],
                "Taxa formatada": formatar_percentual(item["taxa_aprovacao"]),
            }
            for item in bloco["grupos"]
        ]
    )
    return (
        alt.Chart(tabela)
        .mark_bar(color="#1f4e79")
        .encode(
            x=alt.X("Grupo:N", title="Grupo", sort="-y"),
            y=alt.Y(
                "Taxa de aprovação:Q",
                title="Taxa de aprovação",
                axis=alt.Axis(labelExpr=_expressao_eixo_valor(2), format=".0%"),
            ),
            tooltip=[
                alt.Tooltip("Grupo:N", title="Grupo"),
                alt.Tooltip("Taxa formatada:N", title="Taxa de aprovação"),
            ],
        )
        .properties(height=260)
    )


def _grafico_impacto(bloco: dict) -> alt.Chart:
    tabela = pd.DataFrame(
        [
            {
                "Grupo": item["grupo"],
                "Impacto díspar": item["razao_impacto_dispar"],
                "Semáforo": item["semaforo"],
                "Razão formatada": formatar_numero(item["razao_impacto_dispar"], 2),
            }
            for item in bloco["grupos"]
        ]
    )
    barras = (
        alt.Chart(tabela)
        .mark_bar()
        .encode(
            x=alt.X("Grupo:N", title="Grupo"),
            y=alt.Y(
                "Impacto díspar:Q",
                title="Razão de impacto díspar",
                scale=alt.Scale(domain=[0, 1.05]),
                axis=alt.Axis(labelExpr=_expressao_eixo_valor(2)),
            ),
            color=alt.Color(
                "Semáforo:N",
                title="Semáforo",
                scale=alt.Scale(
                    domain=["Adequado", "Atenção", "Alerta"],
                    range=["#1b7f4e", "#b8860b", "#b42318"],
                ),
            ),
            tooltip=[
                alt.Tooltip("Grupo:N", title="Grupo"),
                alt.Tooltip("Razão formatada:N", title="Impacto díspar"),
                alt.Tooltip("Semáforo:N", title="Semáforo"),
            ],
        )
    )
    linha = (
        alt.Chart(pd.DataFrame({"limite": [0.80]}))
        .mark_rule(color="#1b7f4e", strokeDash=[6, 4])
        .encode(y="limite:Q")
    )
    return (barras + linha).properties(height=260)


def _caixa_decisao(rotulo: str, valor: str, cor: str) -> None:
    st.markdown(
        f"""
        <div style="border:1px solid {cor};border-radius:12px;padding:12px 14px;background:#fff;">
          <div style="font-size:0.9rem;color:#444;">{rotulo}</div>
          <div style="font-size:1.45rem;font-weight:700;color:{cor};">{valor}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _aba_visao_geral(lab: dict) -> None:
    metricas_pacote = lab["metricas"]
    metricas = metricas_pacote["metricas"]
    st.subheader("Indicadores da carteira sintética")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("AUC-ROC", formatar_numero(metricas["auc_roc"], 3))
    c2.metric("KS", formatar_numero(metricas["ks"], 3))
    c3.metric("Gini", formatar_numero(metricas["gini"], 3))
    c4.metric("Taxa de aprovação", formatar_percentual(metricas_pacote["taxa_aprovacao"]))
    c5.metric("PD média", formatar_percentual(metricas_pacote["pd_media"]))

    st.caption(
        f"Escore de Brier no teste: {formatar_numero(metricas['brier'], 3)}. "
        f"Propostas: {metricas_pacote['n_propostas']}. "
        f"Inadimplência observada: {formatar_percentual(metricas_pacote['taxa_inadimplencia'])}."
    )

    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**Curva ROC**")
        st.altair_chart(_grafico_roc(lab["curvas"]), width="stretch")
    with g2:
        st.markdown("**Curva KS**")
        st.altair_chart(_grafico_ks(lab["curvas"]), width="stretch")
    st.markdown("**Propostas por faixa de rating**")
    st.altair_chart(_grafico_rating(lab["carteira_escorada"]), width="stretch")

    matriz = metricas["matriz_confusao"]
    st.markdown("**Matriz de confusão no conjunto de teste**")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Observado": "Adimplente",
                    "Previsto adimplente": matriz["verdadeiro_negativo"],
                    "Previsto inadimplente": matriz["falso_positivo"],
                },
                {
                    "Observado": "Inadimplente",
                    "Previsto adimplente": matriz["falso_negativo"],
                    "Previsto inadimplente": matriz["verdadeiro_positivo"],
                },
            ]
        ),
        hide_index=True,
        width="stretch",
    )


def _aba_simulador(lab: dict) -> None:
    st.subheader("Simule uma proposta de pessoa física")
    st.caption(
        "Os controles abaixo alimentam o motor de PD. Faixa etária e região aparecem "
        "só para registro e não entram no modelo."
    )
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        renda = st.slider("Renda mensal (R$)", 1500, 30000, 6500, 100)
        dti = st.slider("Comprometimento de renda", 0.05, 0.80, 0.32, 0.01)
        valor = st.slider("Valor solicitado (R$)", 1000, 80000, 18000, 500)
    with col_b:
        prazo = st.selectbox("Prazo (meses)", PRAZOS_MESES, index=3)
        relacionamento = st.slider("Tempo de relacionamento (meses)", 0, 240, 36, 1)
        atrasos = st.slider("Atrasos nos últimos 12 meses", 0, 8, 0, 1)
    with col_c:
        score = st.slider("Escore externo", 300, 900, 680, 5)
        garantia = st.selectbox("Possui garantia", ("Não", "Sim"))
        faixa = st.selectbox("Faixa etária (somente auditoria)", FAIXAS_ETARIAS, index=2)
        regiao = st.selectbox("Região (somente auditoria)", REGIOES, index=3)

    proposta = {
        "id_proposta": "PROP-SIMULADA",
        "renda_mensal": float(renda),
        "comprometimento_renda": float(dti),
        "valor_solicitado": float(valor),
        "prazo_meses": int(prazo),
        "tempo_relacionamento_meses": int(relacionamento),
        "atrasos_12m": int(atrasos),
        "score_externo": int(score),
        "possui_garantia": 1 if garantia == "Sim" else 0,
        "faixa_etaria": faixa,
        "regiao": regiao,
    }
    avaliacao = avaliar_proposta(proposta, pacote=lab["pacote"])
    explicacao = explicar_proposta(proposta, pacote=lab["pacote"])

    d1, d2, d3 = st.columns(3)
    with d1:
        _caixa_decisao(
            "Probabilidade de inadimplência",
            formatar_pd(avaliacao["probabilidade_inadimplencia"]),
            "#1f4e79",
        )
    with d2:
        _caixa_decisao("Rating", avaliacao["rating"], "#1f4e79")
    with d3:
        _caixa_decisao(
            "Decisão sugerida",
            avaliacao["decisao"],
            CORES_DECISAO[avaliacao["decisao"]],
        )

    st.markdown("**Contribuições SHAP da proposta**")
    st.altair_chart(_grafico_shap(explicacao), width="stretch")
    st.caption(
        "Barras vermelhas aumentam o risco estimado. Barras verdes reduzem o risco. "
        "A contribuição é local a esta proposta."
    )

    aumenta = (
        ", ".join(item["rotulo"] for item in explicacao["aumentam_risco"][:3])
        or "nenhum fator relevante"
    )
    reduz = (
        ", ".join(item["rotulo"] for item in explicacao["reduzem_risco"][:3])
        or "nenhum fator relevante"
    )
    st.markdown(f"**Aumentaram o risco:** {aumenta}.")
    st.markdown(f"**Reduziram o risco:** {reduz}.")
    st.info(AVISO_DECISAO_AUTOMATIZADA)

    parecer = montar_parecer_proposta(proposta, pacote=lab["pacote"], permitir_ia=False)
    st.download_button(
        "Baixar parecer em Markdown",
        data=parecer.encode("utf-8"),
        file_name="parecer_proposta.md",
        mime="text/markdown",
    )
    with st.expander("Prévia do parecer"):
        st.markdown(parecer)


def _tabela_equidade(bloco: dict) -> pd.DataFrame:
    linhas = []
    for item in bloco["grupos"]:
        fn = item["taxa_falso_negativo"]
        linhas.append(
            {
                "Grupo": item["grupo"],
                "Propostas": item["n"],
                "Taxa de aprovação": formatar_percentual(item["taxa_aprovacao"]),
                "PD média": formatar_percentual(item["pd_media"]),
                "Falsos negativos": "—" if fn is None else formatar_percentual(fn),
                "Impacto díspar": formatar_numero(item["razao_impacto_dispar"], 2),
                "Semáforo": item["semaforo"],
            }
        )
    return pd.DataFrame(linhas)


def _aba_equidade(lab: dict) -> None:
    equidade = lab["equidade"]
    st.subheader("Auditoria de equidade")
    st.write(equidade["regra"])
    st.caption(equidade["definicao_falso_negativo"])
    st.caption(
        "Faixa etária e região não entram no modelo. A auditoria mede se a política "
        "produz taxas de aprovação diferentes entre grupos sintéticos."
    )

    for chave, titulo in (("faixa_etaria", "Faixa etária"), ("regiao", "Região")):
        bloco = equidade["atributos"][chave]
        st.markdown(f"### {titulo}")
        cor = CORES_SEMAFORO[bloco["pior_semaforo"]]
        st.markdown(
            f"Pior razão: **{formatar_numero(bloco['pior_razao'], 2)}** "
            f"no grupo **{bloco['pior_grupo']}** — "
            f"<span style='color:{cor};font-weight:700;'>{bloco['pior_semaforo']}</span>. "
            f"Referência: {bloco['grupo_referencia']}.",
            unsafe_allow_html=True,
        )
        g1, g2 = st.columns(2)
        with g1:
            st.markdown(f"**Taxa de aprovação por {titulo.lower()}**")
            st.altair_chart(_grafico_aprovacao(bloco), width="stretch")
        with g2:
            st.markdown(f"**Impacto díspar por {titulo.lower()}**")
            st.altair_chart(_grafico_impacto(bloco), width="stretch")
        st.dataframe(_tabela_equidade(bloco), hide_index=True, width="stretch")


def _aba_model_card(lab: dict) -> None:
    st.subheader("Ficha do modelo e governança")
    st.caption(
        "Documento gerado automaticamente em português, com objetivo, dados sintéticos, "
        "métricas, equidade, limitações e plano de monitoramento."
    )
    ficha = lab["model_card"]
    st.download_button(
        "Baixar ficha do modelo",
        data=ficha.encode("utf-8"),
        file_name="model_card.md",
        mime="text/markdown",
    )
    st.markdown(ficha)


def main() -> None:
    st.set_page_config(
        page_title="Laboratório de Crédito Explicável",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    _injetar_estilo()
    st.title("Laboratório de Crédito Explicável")
    st.caption(
        "Análise de risco, explicabilidade e governança de IA para varejo bancário. Versão 0.1."
    )
    st.warning(AVISO_EDUCACIONAL)

    lab = _carregar_laboratorio()
    aba1, aba2, aba3, aba4 = st.tabs(
        [
            "Visão Geral da Carteira",
            "Simulador de Proposta (XAI)",
            "Auditoria de Equidade",
            "Model Card e Governança",
        ]
    )
    with aba1:
        _aba_visao_geral(lab)
    with aba2:
        _aba_simulador(lab)
    with aba3:
        _aba_equidade(lab)
    with aba4:
        _aba_model_card(lab)


if __name__ == "__main__":
    main()
