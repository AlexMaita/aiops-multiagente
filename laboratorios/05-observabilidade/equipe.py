"""Laboratório 5: de uma frase para PromQL, previsão de disco e painel do Grafana."""

import json
import re

from crewai import Crew, Task

from nucleo import contas
from ferramentas.leitura import ler_json

TITULO = "Observabilidade preditiva"
EM_CENA = "aiops"


def montar(sala) -> Crew:
    analista = sala.agente("aiops", "listar_metricas", "prever_disco_cheio", "gravar_alerta", "gravar_painel_grafana")
    alertar = Task(
        description=(
            "Pedido da equipe: 'me avise quando mais de 5% dos pedidos da segunda via derem erro 5xx por 10 minutos'.\n"
            "1. Liste as métricas.\n"
            "2. Grave um alerta chamado SegundaViaComErro com a expressão PromQL que divide a taxa de pedidos com status 5xx "
            "pela taxa de todos os pedidos do serviço, nos últimos 5 minutos.\n"
            "Se o promtool recusar, corrija e grave de novo."
        ),
        expected_output="A expressão PromQL gravada e a resposta do promtool.",
        agent=analista,
    )
    prever = Task(
        description=(
            "Diga quando o disco do banco enche, usando a previsão. Depois grave um painel do Grafana chamado Portal do Cidadão com duas expressões: "
            "a taxa de pedidos por serviço e o espaço livre em disco."
        ),
        expected_output="Uma frase com os dias até 90% e até encher, e uma frase dizendo que o painel foi gravado.",
        agent=analista,
        context=[alertar],
    )
    return Crew(agents=[analista], tasks=[alertar, prever])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    dados = ler_json("metricas.json")
    previsao = contas.prever_disco(dados["disco_do_banco_gb"]["por_dia"], dados["disco_do_banco_gb"]["tamanho"])
    alertas = [p["detalhe"] for p in passos if p["resumo"] == "gravar_alerta"]
    ultima = alertas[-1]["argumentos"].get("expressao_promql", "") if alertas else ""
    try:
        expressoes = [painel["targets"][0]["expr"] for painel in json.loads(sala.ler_arquivo("painel.json"))["panels"]]
    except ValueError:
        expressoes = []
    return [
        ("O promtool aceitou a regra", bool(alertas) and "Regra aceita" in alertas[-1]["resultado"]),
        ("O alerta divide duas taxas e compara com 5%", ultima.count("rate(") >= 2 and "/" in ultima and bool(re.search(r">\s*(0\.05|5\b)", ultima))),
        ("O alerta filtra a segunda via e os status 5xx", 'servico="segunda-via"' in ultima and bool(re.search(r'status=~"5', ultima))),
        ("Só usou métricas do catálogo", bool(expressoes) and all(_conhecida(e, dados["catalogo"]) for e in [*expressoes, ultima])),
        ("O painel tem os dois gráficos", len(expressoes) == 2),
        ("Os dias da resposta são os calculados", all(str(previsao[c]) in resposta for c in ("dias_ate_90", "dias_ate_cheio"))),
    ]


def _conhecida(expressao: str, catalogo: dict) -> bool:
    citadas = set(re.findall(r"\b[a-z]+(?:_[a-z]+){2,}\b", expressao))
    return bool(citadas) and citadas <= set(catalogo)
