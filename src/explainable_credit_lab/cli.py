"""Linha de comando do laboratório de crédito explicável."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from explainable_credit_lab.caminhos import caminho_exemplo_proposta, raiz_projeto
from explainable_credit_lab.constantes import N_PROPOSTAS_PADRAO, SEMENTE_PADRAO
from explainable_credit_lab.dados import gerar_e_salvar
from explainable_credit_lab.explicabilidade import explicar_proposta
from explainable_credit_lab.formato import formatar_numero, formatar_pd, formatar_reais
from explainable_credit_lab.modelo import avaliar_proposta, carregar_pacote, garantir_artefatos
from explainable_credit_lab.parecer import (
    carregar_proposta_json,
    gravar_parecer,
    montar_parecer_carteira,
    montar_parecer_proposta,
)
from explainable_credit_lab.pipeline import executar_treino


def comando_gerar_dados(args: argparse.Namespace) -> int:
    quadro = gerar_e_salvar(n_propostas=args.quantidade, semente=args.semente)
    taxa = float(quadro["inadimplente"].mean())
    print(f"Carteira sintética gravada com {len(quadro)} propostas.")
    print(f"Semente: {args.semente}. Taxa de inadimplência: {formatar_numero(taxa * 100, 1)}%.")
    print("Arquivo: dados/amostra_propostas.csv")
    return 0


def comando_treinar(args: argparse.Namespace) -> int:
    resultado = executar_treino(semente=args.semente)
    metricas = resultado["metricas"]["metricas"]
    print("Modelo treinado com dados sintéticos.")
    print(f"AUC-ROC: {formatar_numero(metricas['auc_roc'], 3)}")
    print(f"KS: {formatar_numero(metricas['ks'], 3)}")
    print(f"Gini: {formatar_numero(metricas['gini'], 3)}")
    print(f"Escore de Brier: {formatar_numero(metricas['brier'], 3)}")
    print(
        "Taxa de aprovação: "
        f"{formatar_numero(resultado['metricas']['taxa_aprovacao'] * 100, 1)}%"
    )
    print("Artefatos gravados em artefatos/, inclusive a ficha do modelo.")
    return 0


def _proposta_dos_argumentos(args: argparse.Namespace) -> dict:
    if args.arquivo:
        return carregar_proposta_json(Path(args.arquivo))
    campos = {
        "renda_mensal": args.renda_mensal,
        "comprometimento_renda": args.comprometimento_renda,
        "valor_solicitado": args.valor_solicitado,
        "prazo_meses": args.prazo_meses,
        "tempo_relacionamento_meses": args.tempo_relacionamento_meses,
        "atrasos_12m": args.atrasos_12m,
        "score_externo": args.score_externo,
        "possui_garantia": args.possui_garantia,
    }
    if all(valor is None for valor in campos.values()):
        exemplo = caminho_exemplo_proposta()
        if exemplo.is_file():
            return carregar_proposta_json(exemplo)
        raise ValueError(
            "Informe --arquivo ou os campos da proposta. "
            "Também é possível usar dados/exemplo_proposta.json."
        )
    faltando = [nome for nome, valor in campos.items() if valor is None]
    if faltando:
        raise ValueError("Faltam campos da proposta: " + ", ".join(faltando))
    if args.faixa_etaria:
        campos["faixa_etaria"] = args.faixa_etaria
    if args.regiao:
        campos["regiao"] = args.regiao
    if args.id_proposta:
        campos["id_proposta"] = args.id_proposta
    return campos


def comando_avaliar(args: argparse.Namespace) -> int:
    garantir_artefatos()
    proposta = _proposta_dos_argumentos(args)
    pacote = carregar_pacote()
    avaliacao = avaliar_proposta(proposta, pacote=pacote)
    explicacao = explicar_proposta(proposta, pacote=pacote)
    print("Avaliação da proposta sintética")
    if proposta.get("id_proposta"):
        print(f"Identificador: {proposta['id_proposta']}")
    if "renda_mensal" in proposta:
        print(f"Renda mensal: {formatar_reais(float(proposta['renda_mensal']))}")
    print(f"PD: {formatar_pd(avaliacao['probabilidade_inadimplencia'])}")
    print(f"Rating: {avaliacao['rating']}")
    print(f"Decisão: {avaliacao['decisao']}")
    print("Fatores SHAP:")
    for item in explicacao["top_fatores"]:
        print(
            f"- {item['rotulo']}: {item['efeito']} "
            f"(contribuição {formatar_numero(item['contribuicao'], 3)})"
        )
    return 0


def comando_parecer(args: argparse.Namespace) -> int:
    garantir_artefatos()
    if args.tipo == "carteira":
        from explainable_credit_lab.equidade import auditar_carteira, carregar_equidade
        from explainable_credit_lab.governanca import gerar_model_card
        from explainable_credit_lab.modelo import carregar_metricas

        try:
            equidade = carregar_equidade()
        except FileNotFoundError:
            artefatos = garantir_artefatos()
            equidade = auditar_carteira(artefatos["carteira_escorada"], persistir=True)
            gerar_model_card(persistir=True)
        texto = montar_parecer_carteira(
            permitir_ia=not args.sem_ia,
            metricas_pacote=carregar_metricas(),
            equidade=equidade,
        )
        destino_padrao = Path("saidas/parecer_carteira.md")
    else:
        proposta = _proposta_dos_argumentos(args)
        texto = montar_parecer_proposta(proposta, permitir_ia=not args.sem_ia)
        destino_padrao = Path("saidas/parecer_proposta.md")

    destino = Path(args.saida) if args.saida else destino_padrao
    gravar_parecer(texto, destino)
    print(f"Parecer gravado em {destino}.")
    if args.mostrar:
        print()
        print(texto)
    return 0


def comando_painel(args: argparse.Namespace) -> int:
    painel_py = Path(__file__).resolve().parent / "painel.py"
    comando = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(painel_py),
        "--server.headless",
        "true",
        "--server.port",
        str(args.porta),
        "--browser.gatherUsageStats",
        "false",
        "--client.toolbarMode",
        "minimal",
    ]
    print(f"Abrindo o painel em http://127.0.0.1:{args.porta}")
    print("Para encerrar, use Ctrl+C.")
    ambiente = os.environ.copy()
    concluido = subprocess.run(comando, cwd=str(raiz_projeto()), env=ambiente, check=False)
    return int(concluido.returncode)


class FormatadorAjudaPortugues(argparse.HelpFormatter):
    """Troca os títulos padrão do argparse, que saem em inglês."""

    def add_usage(self, usage, actions, groups, prefix=None):
        if prefix is None:
            prefix = "uso: "
        super().add_usage(usage, actions, groups, prefix)

    def start_section(self, heading):
        traducoes = {
            "positional arguments": "argumentos",
            "options": "opções",
            "optional arguments": "opções",
        }
        super().start_section(traducoes.get(heading, heading))


def _traduzir_erro_argparse(mensagem: str) -> str:
    trocas = (
        ("the following arguments are required: ", "faltam os argumentos: "),
        ("unrecognized arguments: ", "argumentos não reconhecidos: "),
        ("invalid choice: ", "escolha inválida: "),
        (" (choose from ", " (escolha entre "),
        ("invalid float value: ", "valor decimal inválido: "),
        ("invalid int value: ", "valor inteiro inválido: "),
        ("expected one argument", "esperava um argumento"),
        ("expected at least one argument", "esperava ao menos um argumento"),
        ("not allowed with argument ", "não pode ser usado com o argumento "),
        ("ambiguous option: ", "opção ambígua: "),
        ("ignored explicit argument ", "argumento explícito ignorado "),
    )
    texto = mensagem
    for origem, destino in trocas:
        texto = texto.replace(origem, destino)
    return texto


class AnalisadorArgumentos(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("formatter_class", FormatadorAjudaPortugues)
        kwargs.setdefault("add_help", False)
        super().__init__(*args, **kwargs)
        self.add_argument("-h", "--help", action="help", help="mostra esta ajuda e encerra")

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: erro: {_traduzir_erro_argparse(message)}\n")


def _adicionar_campos_proposta(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--arquivo", help="JSON com os campos da proposta.")
    parser.add_argument("--id-proposta", dest="id_proposta", help="Identificador sintético.")
    parser.add_argument(
        "--renda-mensal", dest="renda_mensal", type=float, help="Renda mensal em reais."
    )
    parser.add_argument(
        "--comprometimento-renda",
        dest="comprometimento_renda",
        type=float,
        help="Comprometimento de renda, entre 0 e 1.",
    )
    parser.add_argument(
        "--valor-solicitado", dest="valor_solicitado", type=float, help="Valor solicitado em reais."
    )
    parser.add_argument("--prazo-meses", dest="prazo_meses", type=int, help="Prazo em meses.")
    parser.add_argument(
        "--tempo-relacionamento-meses",
        dest="tempo_relacionamento_meses",
        type=int,
        help="Tempo de relacionamento em meses.",
    )
    parser.add_argument(
        "--atrasos-12m", dest="atrasos_12m", type=int, help="Quantidade de atrasos em 12 meses."
    )
    parser.add_argument("--score-externo", dest="score_externo", type=int, help="Escore externo.")
    parser.add_argument(
        "--possui-garantia",
        dest="possui_garantia",
        type=int,
        choices=(0, 1),
        help="1 se houver garantia, 0 caso contrário.",
    )
    parser.add_argument(
        "--faixa-etaria", dest="faixa_etaria", help="Faixa etária, usada só na auditoria."
    )
    parser.add_argument("--regiao", dest="regiao", help="Região, usada só na auditoria.")


def construir_parser() -> argparse.ArgumentParser:
    parser = AnalisadorArgumentos(
        prog="explainable-credit-lab",
        description=(
            "Laboratório educacional de crédito explicável com dados sintéticos. "
            "Não decide crédito real e não usa base de instituição financeira."
        ),
    )
    sub = parser.add_subparsers(dest="comando", required=True, title="comandos")

    gerar = sub.add_parser("gerar-dados", help="Gera e grava a base sintética.")
    gerar.add_argument("--quantidade", type=int, default=N_PROPOSTAS_PADRAO)
    gerar.add_argument("--semente", type=int, default=SEMENTE_PADRAO)
    gerar.set_defaults(func=comando_gerar_dados)

    treinar = sub.add_parser("treinar", help="Treina o modelo, audita equidade e gera a ficha.")
    treinar.add_argument("--semente", type=int, default=SEMENTE_PADRAO)
    treinar.set_defaults(func=comando_treinar)

    avaliar = sub.add_parser("avaliar", help="Avalia uma proposta e mostra PD, rating e fatores.")
    _adicionar_campos_proposta(avaliar)
    avaliar.set_defaults(func=comando_avaliar)

    parecer = sub.add_parser("parecer", help="Exporta parecer em Markdown.")
    parecer.add_argument(
        "--tipo",
        choices=("proposta", "carteira"),
        default="proposta",
        help="Parecer individual ou relatório da carteira.",
    )
    parecer.add_argument("--saida", help="Arquivo Markdown de destino.")
    parecer.add_argument("--sem-ia", action="store_true", help="Força o texto determinístico.")
    parecer.add_argument("--mostrar", action="store_true", help="Imprime o parecer no terminal.")
    _adicionar_campos_proposta(parecer)
    parecer.set_defaults(func=comando_parecer)

    painel = sub.add_parser("painel", help="Inicia o painel Streamlit.")
    painel.add_argument("--porta", type=int, default=8501, help="Porta local do painel.")
    painel.set_defaults(func=comando_painel)
    return parser


def principal(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, FileNotFoundError, KeyError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
