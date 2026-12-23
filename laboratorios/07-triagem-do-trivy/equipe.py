"""Laboratório 7: do relatório do scanner para a lista do que corrigir primeiro."""

import re

from crewai import Crew, Task

from ferramentas.leitura import ler_json
from nucleo import trivy

TITULO = "Triagem do relatório do Trivy"
EM_CENA = "vulnerabilidades"
CVE = re.compile(r"\b(?:CVE|GHSA|ALPINE)-[\w-]+", re.IGNORECASE)


def montar(sala) -> Crew:
    analista = sala.agente("vulnerabilidades", "ler_relatorio_trivy")
    triar = Task(
        description=(
            "Leia o relatório do Trivy da imagem da ouvidoria e escreva um resumo para a direção. "
            "Explique a primeira falha em palavras simples, diga o que fazer hoje e o que pode ficar para a semana."
        ),
        expected_output=(
            "Três partes: 'Situação' com os totais por gravidade; 'Hoje' com a primeira falha da lista, o pacote, a versão instalada e a corrigida; "
            "'Nesta semana' com as próximas três falhas, uma por linha, com o código."
        ),
        agent=analista,
    )
    return Crew(agents=[analista], tasks=[triar])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    falhas = trivy.ler_relatorio(ler_json("trivy/relatorio-ouvidoria.json"))
    citadas = CVE.findall(resposta)
    totais = trivy.contar(falhas)
    return [
        ("A primeira falha citada é a mais grave", bool(citadas) and citadas[0] == falhas[0]["id"]),
        ("Só citou falhas do relatório", bool(citadas) and set(citadas) <= {falha["id"] for falha in falhas}),
        ("Citou quatro falhas", len(set(citadas)) == 4),
        ("Disse a versão corrigida", falhas[0]["corrigida"] in resposta),
        ("Os totais estão certos", all(str(quantas) in resposta for quantas in totais.values())),
    ]
