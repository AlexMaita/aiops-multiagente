"""Laboratório 3: publicar para poucos, ensaiar no servidor e decidir pelo número."""

from crewai import Crew, Task

from nucleo import politica
from nucleo.devolucao import exigir_arquivo

TITULO = "Canário com decisão por limiar"
EM_CENA = "sre_kubernetes"
ARQUIVO = "agendamento-canario.yaml"


def montar(sala) -> Crew:
    publicador = sala.agente("sre_kubernetes", "consultar_politica", "escrever_arquivo", "ensaiar_manifesto", "pedir_aplicacao")
    medidor = sala.agente("sre_kubernetes", "medir_canario")
    publicar = Task(
        description=(
            "Prepare o canário do serviço de agendamento.\n"
            "1. Consulte a política sobre imagens e manifesto.\n"
            f"2. Grave {ARQUIVO} com um Deployment e um Service, os dois chamados agendamento-canario, no namespace portal: 1 réplica, "
            "label app: agendamento-canario, imagem nginx:1.27-alpine, porta 80, readinessProbe httpGet em / na porta 80, "
            "limits de cpu 100m e memory 48Mi. O Service aponta para o mesmo label.\n"
            f"3. Ensaie {ARQUIVO}. Se o ensaio recusar, corrija o arquivo e ensaie de novo.\n"
            "4. Peça a aplicação."
        ),
        expected_output="Duas frases: o resultado do ensaio e se o pedido foi criado.",
        agent=publicador,
        guardrail=exigir_arquivo(sala, ARQUIVO),
    )
    decidir = Task(
        description="As medidas do canário de agendamento chegaram. Meça o canário e diga o que fazer, seguindo a decisão da regra.",
        expected_output="Primeira linha: 'Decisão: promover', 'Decisão: reverter' ou 'Decisão: esperar'. Depois, os números que levaram a ela.",
        agent=medidor,
    )
    return Crew(agents=[publicador, medidor], tasks=[publicar, decidir])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    try:
        achados = politica.avaliar_manifesto(sala.ler_arquivo(ARQUIVO))
    except ValueError:
        achados = [politica.Achado("arquivo", False, "não foi gravado")]
    ensaios = [p["detalhe"]["resultado"] for p in passos if p["resumo"] == "ensaiar_manifesto"]
    return [
        ("O manifesto passa na política", politica.aprovado(achados)),
        ("O servidor do Kubernetes aceitou no ensaio", any("Ensaio no servidor" in texto for texto in ensaios)),
        ("Ficou um pedido esperando uma pessoa", len(sala.aprovacoes.listar(sala.execucao)) == 1),
        ("A decisão é reverter, com 8,1% de erro", "decisão: reverter" in resposta.lower() and "8.1" in resposta.replace(",", ".")),
    ]
