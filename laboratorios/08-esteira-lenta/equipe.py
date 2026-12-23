"""Laboratório 8: acelerar a esteira sem perder nenhuma verificação."""

import yaml
from crewai import Crew, Task

from ferramentas.leitura import DADOS
from nucleo.devolucao import exigir_arquivo

TITULO = "Esteira lenta"
EM_CENA = "esteira"
ARQUIVO = "portal.yml"


def montar(sala) -> Crew:
    engenheiro = sala.agente("esteira", "ler_esteira", "escrever_arquivo")
    acelerar = Task(
        description=(
            "A esteira de testes do portal leva mais de 11 minutos.\n"
            "1. Leia a esteira.\n"
            f"2. Grave {ARQUIVO} com a esteira inteira, com cache das dependências do Node no actions/setup-node e com npm ci no lugar de npm install. "
            "Mantenha todos os outros passos e as versões das ações."
        ),
        expected_output="Duas frases: o que mudou e por que fica mais rápido. Não invente um tempo novo.",
        agent=engenheiro,
        guardrail=exigir_arquivo(sala, ARQUIVO),
    )
    return Crew(agents=[engenheiro], tasks=[acelerar])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    antes = _passos((DADOS / "esteira" / "lenta.yml").read_text(encoding="utf-8"))
    try:
        depois = _passos(sala.ler_arquivo(ARQUIVO))
    except (ValueError, yaml.YAMLError, KeyError, TypeError, AttributeError):
        depois = []
    comandos = [p["run"] for p in depois if "run" in p]
    esperados = ["npm ci" if p["run"] == "npm install" else p["run"] for p in antes if "run" in p]
    return [
        ("O arquivo gravado é uma esteira válida", bool(depois)),
        ("Usa cache das dependências", any((p.get("with") or {}).get("cache") == "npm" or "actions/cache" in p.get("uses", "") for p in depois)),
        ("Trocou npm install por npm ci e manteve os outros comandos", comandos == esperados),
        ("Manteve as versões das ações", {p["uses"] for p in antes if "uses" in p} <= {p.get("uses") for p in depois}),
    ]


def _passos(texto: str) -> list[dict]:
    return [passo for trabalho in yaml.safe_load(texto)["jobs"].values() for passo in trabalho["steps"]]
