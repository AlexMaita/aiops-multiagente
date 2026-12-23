"""Laboratório 10: achar o procedimento escrito, copiar o comando certo e registrar o ocorrido."""

import re

from crewai import Crew, Task

from nucleo.caminhos import DADOS
from nucleo.devolucao import exigir_arquivo

TITULO = "Procedimento e registro do ocorrido"
EM_CENA = "procedimentos"
ARQUIVO = "ocorrido.md"


def montar(sala) -> Crew:
    analista = sala.agente("procedimentos", "ler_procedimento", "escrever_arquivo")
    registrar = Task(
        description=(
            "Às 9h12 o banco começou a recusar conexões com 'sorry, too many clients already'. Às 9h31 voltou ao normal.\n"
            "1. Ache o procedimento do serviço banco para conexões esgotadas.\n"
            f"2. Grave {ARQUIVO} com as seções: O que aconteceu, Linha do tempo, Comando do procedimento (o SQL de 'Aliviar', copiado sem mudar nada, "
            "em bloco de código), Quem executa e Para não repetir."
        ),
        expected_output="O comando SQL do procedimento e quem deve executá-lo.",
        agent=analista,
        guardrail=exigir_arquivo(sala, ARQUIVO),
    )
    return Crew(agents=[analista], tasks=[registrar])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    procedimento = (DADOS / "procedimentos" / "conexoes-esgotadas.md").read_text(encoding="utf-8")
    aliviar = re.search(r"## Aliviar.*?```sql\n(.+?)\n```", procedimento, re.DOTALL).group(1)
    try:
        registro = sala.ler_arquivo(ARQUIVO)
    except ValueError:
        registro = ""
    juntos = " ".join(registro.split())
    comandos = re.findall(r"SELECT .+?;", juntos)
    return [
        ("O SQL foi copiado sem mudar nada", aliviar in juntos),
        ("Não há SQL que não esteja no procedimento", bool(comandos) and all(comando in " ".join(procedimento.split()) for comando in comandos)),
        ("Os horários estão no registro", all(re.search(hora, registro) for hora in (r"0?9[h:]12", r"0?9[h:]31"))),
        ("Diz que quem executa é a pessoa de plantão", "plantão" in resposta.lower() or "plantão" in registro.lower()),
    ]
