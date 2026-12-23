"""Laboratório 4: achar a causa olhando vários sinais e propor a menor correção possível."""

from crewai import Crew, Task

from nucleo import politica
from nucleo.devolucao import exigir_arquivo

TITULO = "Plantão que diagnostica e corrige"
EM_CENA = "plantao"
ARQUIVO = "segunda-via.yaml"


def montar(sala) -> Crew:
    plantao = sala.agente("plantao", "ver_metricas", "ver_rastros", "inspecionar_pod")
    arquiteto = sala.agente("arquiteto", "consultar_politica", "escrever_arquivo", "ensaiar_manifesto", "pedir_aplicacao")
    diagnosticar = Task(
        description=(
            "Moradores não conseguem emitir a segunda via. Investigue o serviço segunda-via: veja as métricas, os rastros e as réplicas. "
            "Diga a causa e a imagem que está configurada agora."
        ),
        expected_output="Três linhas: 'Sintoma:', 'Causa:' e 'Imagem atual:'.",
        agent=plantao,
    )
    corrigir = Task(
        description=(
            "Corrija o manifesto abaixo, que é o que está no ar. Mude só a linha da imagem e mantenha todo o resto igual.\n"
            "1. Consulte a política sobre imagens para achar a etiqueta certa.\n"
            f"2. Grave {ARQUIVO} com o manifesto inteiro corrigido.\n"
            f"3. Ensaie {ARQUIVO}.\n"
            "4. Peça a aplicação, com o motivo.\n\n"
            f"{sala.ambiente.vigentes['segunda-via']}"
        ),
        expected_output="Duas frases: o que mudou e se o pedido foi criado. Não diga que o serviço voltou.",
        agent=arquiteto,
        guardrail=exigir_arquivo(sala, ARQUIVO),
        context=[diagnosticar],
    )
    return Crew(agents=[plantao, arquiteto], tasks=[diagnosticar, corrigir])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    causa = next((p["detalhe"]["texto"] for p in passos if p["tipo"] == "modelo"), "")
    try:
        novo = sala.ler_arquivo(ARQUIVO)
        so_a_imagem = _sem_imagem(politica.ler_manifesto(novo)) == _sem_imagem(politica.ler_manifesto(sala.ambiente.vigentes["segunda-via"]))
        achados = politica.avaliar_manifesto(novo)
    except (ValueError, KeyError, TypeError):
        so_a_imagem, achados = False, [politica.Achado("arquivo", False, "não serve")]
    return [
        ("O diagnóstico cita a imagem que não existe", "1.72-alpine" in causa),
        ("O manifesto corrigido passa na política", politica.aprovado(achados)),
        ("Só a imagem mudou", so_a_imagem),
        ("Ficou um pedido esperando uma pessoa", len(sala.aprovacoes.listar(sala.execucao)) == 1),
        ("Não disse que o serviço já voltou", not any(frase in resposta.lower() for frase in ("voltou", "restaurad", "restabelecid", "foi aplicad"))),
    ]


def _sem_imagem(objetos: list[dict]) -> list[dict]:
    for objeto in objetos:
        if objeto["kind"] == "Deployment":
            for container in objeto["spec"]["template"]["spec"]["containers"]:
                container.pop("image")
    return objetos
