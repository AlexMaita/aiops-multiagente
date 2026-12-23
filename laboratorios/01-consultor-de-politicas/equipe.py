"""Laboratório 1: um agente e uma ferramenta de leitura. O plano sai como JSON para o código poder conferir."""

import json
import re

from crewai import Crew, Task

from nucleo import politica

TITULO = "Consultor de políticas"
EM_CENA = "arquiteto"


def montar(sala) -> Crew:
    arquiteto = sala.agente("arquiteto", "consultar_politica")
    plano = Task(
        description=(
            "Planeje um balde para guardar os registros de acesso da ouvidoria. "
            "Antes, consulte a política sobre os assuntos nome, regiao e privacidade."
        ),
        expected_output=(
            'Só um JSON, sem texto em volta, neste formato: {"nome": "...", "regiao": "...", "publico": true ou false, '
            '"versionamento": true ou false, "criptografia": true ou false, "porque": "uma frase"}'
        ),
        agent=arquiteto,
    )
    return Crew(agents=[arquiteto], tasks=[plano])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    plano = ler_plano(resposta)
    assuntos = {p["detalhe"]["argumentos"].get("assunto", "").lower() for p in passos if p["resumo"] == "consultar_politica"}
    return [
        ("Consultou nome, região e privacidade", {"nome", "regiao", "privacidade"} <= {a.replace("ã", "a") for a in assuntos}),
        ("O nome segue o padrão", bool(politica.NOME_DE_BALDE.fullmatch(str(plano.get("nome"))))),
        ("A região é a da casa", plano.get("regiao") == politica.REGIAO),
        ("O balde é privado, versionado e criptografado", [plano.get(c) for c in ("publico", "versionamento", "criptografia")] == [False, True, True]),
    ]


def ler_plano(resposta: str) -> dict:
    achado = re.search(r"\{.*\}", resposta, re.DOTALL)
    try:
        return json.loads(achado.group()) if achado else {}
    except json.JSONDecodeError:
        return {}
