"""Parecer individual e relatório executivo da carteira, com IA opcional."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from explainable_credit_lab.constantes import (
    AVISO_DECISAO_AUTOMATIZADA,
    AVISO_EDUCACIONAL,
    ROTULOS_ATRIBUTOS,
)
from explainable_credit_lab.equidade import carregar_equidade
from explainable_credit_lab.explicabilidade import explicar_proposta
from explainable_credit_lab.formato import (
    formatar_numero,
    formatar_pd,
    formatar_percentual,
    formatar_reais,
)
from explainable_credit_lab.modelo import avaliar_proposta, carregar_metricas, carregar_pacote


def _formatar_valor_atributo(atributo: str, valor: Any) -> str:
    if atributo in {"renda_mensal", "valor_solicitado"}:
        return formatar_reais(float(valor), 0)
    if atributo == "comprometimento_renda":
        return formatar_percentual(float(valor), 1)
    if atributo == "possui_garantia":
        return "Sim" if int(valor) == 1 else "Não"
    if atributo in {"prazo_meses", "tempo_relacionamento_meses", "atrasos_12m", "score_externo"}:
        return formatar_numero(float(valor), 0)
    return str(valor)


def _bloco_fatores(explicacao: dict[str, Any]) -> str:
    linhas = ["## Fatores que mais pesaram nesta proposta", ""]
    linhas.append("| Fator | Valor | Contribuição | Efeito |")
    linhas.append("| --- | --- | ---: | --- |")
    for item in explicacao["top_fatores"]:
        linhas.append(
            "| {rotulo} | {valor} | {contrib} | {efeito} |".format(
                rotulo=item["rotulo"],
                valor=_formatar_valor_atributo(item["atributo"], item["valor"]),
                contrib=formatar_numero(item["contribuicao"], 3),
                efeito=item["efeito"],
            )
        )
    linhas.append("")
    if explicacao["aumentam_risco"]:
        nomes = ", ".join(item["rotulo"] for item in explicacao["aumentam_risco"][:3])
        linhas.append(f"Fatores que **aumentaram** o risco: {nomes}.")
    if explicacao["reduzem_risco"]:
        nomes = ", ".join(item["rotulo"] for item in explicacao["reduzem_risco"][:3])
        linhas.append(f"Fatores que **reduziram** o risco: {nomes}.")
    linhas.append("")
    return "\n".join(linhas)


def montar_parecer_proposta(
    proposta: dict[str, Any],
    pacote: dict[str, Any] | None = None,
    permitir_ia: bool = True,
) -> str:
    """Gera o parecer Markdown de uma proposta, offline por padrão."""
    if pacote is None:
        pacote = carregar_pacote()
    avaliacao = avaliar_proposta(proposta, pacote=pacote)
    explicacao = explicar_proposta(proposta, pacote=pacote)
    identificador = proposta.get("id_proposta", "proposta simulada")

    linhas_atributos = ["| Campo | Valor |", "| --- | --- |"]
    for chave, rotulo in ROTULOS_ATRIBUTOS.items():
        if chave in proposta and chave not in {"inadimplente"}:
            linhas_atributos.append(
                f"| {rotulo} | {_formatar_valor_atributo(chave, proposta[chave])} |"
            )

    texto = f"""# Parecer de crédito — {identificador}

{AVISO_EDUCACIONAL}

## Resultado da simulação

- **Probabilidade de inadimplência (PD):** {formatar_pd(avaliacao["probabilidade_inadimplencia"])}
- **Rating:** {avaliacao["rating"]}
- **Decisão sugerida:** {avaliacao["decisao"]}
- **Versão do modelo:** {avaliacao["versao_modelo"]}

{AVISO_DECISAO_AUTOMATIZADA}

## Dados da proposta

{chr(10).join(linhas_atributos)}

Faixa etária e região, quando informadas, servem apenas para auditoria e **não** entram no cálculo da PD.

{_bloco_fatores(explicacao)}
## Leitura determinística

A PD estimada foi {formatar_pd(avaliacao["probabilidade_inadimplencia"])}, o que posiciona a proposta no rating **{avaliacao["rating"]}** e na decisão **{avaliacao["decisao"]}**. A explicação acima lista os fatores locais que mais afastaram o risco do valor de referência do modelo. Esta leitura não usa dado real de cliente.

"""
    if permitir_ia:
        enriquecido = _enriquecer_com_ia(texto, tipo="proposta")
        if enriquecido:
            texto += "## Narrativa complementar gerada com IA\n\n" + enriquecido.strip() + "\n"
    return texto


def montar_parecer_carteira(
    permitir_ia: bool = True,
    metricas_pacote: dict[str, Any] | None = None,
    equidade: dict[str, Any] | None = None,
) -> str:
    """Gera o relatório executivo da carteira sintética."""
    if metricas_pacote is None:
        metricas_pacote = carregar_metricas()
    if equidade is None:
        equidade = carregar_equidade()
    metricas = metricas_pacote["metricas"]
    faixa = equidade["atributos"]["faixa_etaria"]
    regiao = equidade["atributos"]["regiao"]

    texto = f"""# Relatório executivo da carteira sintética

{AVISO_EDUCACIONAL}

## Indicadores principais

- Propostas analisadas: **{metricas_pacote["n_propostas"]}**
- Taxa de inadimplência observada: **{formatar_percentual(metricas_pacote["taxa_inadimplencia"])}**
- PD média estimada: **{formatar_percentual(metricas_pacote["pd_media"])}**
- Taxa de aprovação automática: **{formatar_percentual(metricas_pacote["taxa_aprovacao"])}**
- AUC-ROC: **{formatar_numero(metricas["auc_roc"], 3)}**
- KS: **{formatar_numero(metricas["ks"], 3)}**
- Gini: **{formatar_numero(metricas["gini"], 3)}**
- Escore de Brier: **{formatar_numero(metricas["brier"], 3)}**

## Distribuição por rating

| Rating | Propostas |
| --- | ---: |
"""
    for rating in ("A", "B", "C", "D", "E"):
        texto += f"| {rating} | {metricas_pacote['distribuicao_rating'].get(rating, 0)} |\n"

    texto += "\n## Distribuição por decisão\n\n| Decisão | Propostas |\n| --- | ---: |\n"
    for decisao in ("Aprovar", "Mesa de Crédito", "Recusar"):
        texto += f"| {decisao} | {metricas_pacote['distribuicao_decisao'].get(decisao, 0)} |\n"

    texto += f"""
## Equidade

- Faixa etária: pior razão {formatar_numero(faixa["pior_razao"], 2)} no grupo {faixa["pior_grupo"]} ({faixa["pior_semaforo"]}).
- Região: pior razão {formatar_numero(regiao["pior_razao"], 2)} no grupo {regiao["pior_grupo"]} ({regiao["pior_semaforo"]}).

A regra dos 80% é um alerta educacional. Diferença de aprovação entre grupos sintéticos pede investigação, não uso do atributo demográfico no modelo.

## Encaminhamento

Manter a mesa de crédito para o rating C, revisar periodicamente o Model Card e não promover o laboratório a motor de decisão real sem dados autorizados, validação independente e supervisão humana.

"""
    if permitir_ia:
        enriquecido = _enriquecer_com_ia(texto, tipo="carteira")
        if enriquecido:
            texto += "## Narrativa complementar gerada com IA\n\n" + enriquecido.strip() + "\n"
    return texto


def gravar_parecer(texto: str, caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def carregar_proposta_json(caminho: Path) -> dict[str, Any]:
    if not caminho.is_file():
        raise FileNotFoundError(f"Arquivo de proposta não encontrado: {caminho}")
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if not isinstance(dados, dict):
        raise ValueError("O arquivo JSON da proposta precisa ser um objeto.")
    return dados


def _chave_ia() -> tuple[str, str] | None:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic", os.environ["ANTHROPIC_API_KEY"]
    if os.environ.get("OPENAI_API_KEY"):
        return "openai", os.environ["OPENAI_API_KEY"]
    return None


def _enriquecer_com_ia(texto_base: str, tipo: str) -> str | None:
    """Tenta uma narrativa curta. Falha de rede ou ausência de chave não interrompe o fluxo."""
    chave = _chave_ia()
    if chave is None:
        return None
    instrucao = (
        "Você é um analista educacional de crédito. Reescreva um comentário curto, "
        "em português brasileiro, usando somente os números e fatos do parecer abaixo. "
        "Não invente valores, não cite banco real e não dê recomendação de investimento. "
        f"Tipo de documento: {tipo}."
    )
    try:
        if chave[0] == "anthropic":
            return _chamar_anthropic(chave[1], instrucao, texto_base)
        return _chamar_openai(chave[1], instrucao, texto_base)
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError):
        return None


def _chamar_anthropic(chave: str, instrucao: str, texto_base: str) -> str:
    modelo = os.environ.get("ANTHROPIC_MODEL", "claude-3-5-haiku-latest")
    corpo = {
        "model": modelo,
        "max_tokens": 400,
        "messages": [
            {"role": "user", "content": instrucao + "\n\n" + texto_base[:6000]},
        ],
    }
    pedido = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(corpo).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": chave,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=20) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))
    blocos = dados.get("content") or []
    textos = [bloco.get("text", "") for bloco in blocos if bloco.get("type") == "text"]
    return "\n".join(textos).strip()


def _chamar_openai(chave: str, instrucao: str, texto_base: str) -> str:
    modelo = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1/chat/completions")
    corpo = {
        "model": modelo,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": instrucao},
            {"role": "user", "content": texto_base[:6000]},
        ],
    }
    pedido = urllib.request.Request(
        url,
        data=json.dumps(corpo).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "authorization": f"Bearer {chave}",
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=20) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))
    return str(dados["choices"][0]["message"]["content"]).strip()
