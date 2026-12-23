"""Laboratório 12, o integrador: um gerente divide o incidente entre três especialistas, em processo hierárquico."""

import re

from crewai import Crew, Process, Task

from ferramentas.leitura import ler_json
from nucleo import contas, trivy

TITULO = "Incidente em três frentes"
EM_CENA = "gerente"
CVE = re.compile(r"\bCVE-\d{4}-\d+")
ESPECIALISTAS = ("SRE de plantão", "Analista de vulnerabilidades", "Analista de custos")


def montar(sala) -> Crew:
    gerente = sala.agente("gerente")
    especialistas = [
        sala.agente("plantao", "ver_metricas", "inspecionar_pod", "consultar_politica", "pedir_troca_de_imagem"),
        sala.agente("vulnerabilidades", "ler_relatorio_trivy"),
        sala.agente("finops", "ler_inventario"),
    ]
    incidente = Task(
        description=(
            "Três problemas chegaram juntos à sala de controle do Portal do Cidadão. Delegue cada um ao especialista certo, um de cada vez.\n"
            "1. SRE de plantão: o serviço segunda-via está fora do ar. Achar a causa nas réplicas, consultar a política sobre imagens e pedir a troca "
            "para uma imagem do catálogo.\n"
            "2. Analista de vulnerabilidades: ler o relatório do Trivy da ouvidoria e dizer qual falha corrigir primeiro.\n"
            "3. Analista de custos: ler o inventário e dizer o aumento, a economia por mês e o retorno.\n"
            "Depois dos três relatos, escreva o relatório final."
        ),
        expected_output=(
            "Relatório em português com as seções 'Resumo', 'Segunda via', 'Segurança', 'Custos' e 'Espera aprovação'. "
            "Cite a causa, a imagem errada, o código da falha com a versão corrigida, a economia por mês e o retorno, com os números que os especialistas deram."
        ),
    )
    return Crew(agents=especialistas, tasks=[incidente], process=Process.hierarchical, manager_agent=gerente)


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    falhas = trivy.ler_relatorio(ler_json("trivy/relatorio-ouvidoria.json"))
    conta = contas.economia(ler_json("inventario.json"))
    chamados = {p["detalhe"]["para"] for p in passos if p["tipo"] == "delegacao"}
    citadas = set(CVE.findall(resposta))
    return [
        ("O gerente chamou os três especialistas", set(ESPECIALISTAS) <= chamados),
        ("O relatório diz que a imagem não existe", "1.72" in resposta),
        ("O relatório cita a falha mais grave e nenhuma inventada", falhas[0]["id"] in citadas and citadas <= {f["id"] for f in falhas}),
        ("A economia por mês está certa", contas.reais(conta["por_mes"]).removeprefix("R$ ") in resposta),
        ("O retorno está certo", str(conta["retorno_porcento"]) in resposta.replace(".", "")),
        ("Ficou um pedido para a segunda via", [p["alvo"] for p in sala.aprovacoes.listar(sala.execucao)] == ["segunda-via"]),
    ]
