"""Laboratório 9: o código soma, o agente explica."""

from crewai import Crew, Task

from ferramentas.leitura import ler_json
from nucleo import contas

TITULO = "Custos da nuvem"
EM_CENA = "finops"


def montar(sala) -> Crew:
    analista = sala.agente("finops", "ler_inventario")
    explicar = Task(
        description="O gasto da nuvem subiu. Leia o inventário e escreva a proposta de economia para a direção.",
        expected_output=(
            "Uma frase com o aumento, uma linha para cada recurso com a ação e a economia por mês, "
            "e uma linha final com a economia por mês, a economia por ano e o retorno."
        ),
        agent=analista,
    )
    return Crew(agents=[analista], tasks=[explicar])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    inventario = ler_json("inventario.json")
    conta = contas.economia(inventario)
    parados = {item["id"] for item in conta["itens"]}
    return [
        ("O aumento está certo", str(conta["aumento_porcento"]).removesuffix(".0") in resposta),
        ("Citou todos os recursos a mudar", all(nome in resposta for nome in parados)),
        ("Não mexeu em recurso que está em uso", not any(r["id"] in resposta for r in inventario["recursos"] if r["id"] not in parados)),
        ("Economia por mês e por ano certas", all(contas.reais(conta[c]).removeprefix("R$ ") in resposta for c in ("por_mes", "por_ano"))),
        ("O retorno está certo", str(conta["retorno_porcento"]) in resposta.replace(".", "")),
    ]
