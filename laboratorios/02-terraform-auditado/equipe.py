"""Laboratório 2: um agente escreve, outro audita com ferramentas de verdade."""

from crewai import Crew, Task

from nucleo import politica
from nucleo.devolucao import exigir_arquivo

TITULO = "Terraform escrito e auditado"
EM_CENA = "auditor"


def montar(sala) -> Crew:
    arquiteto = sala.agente("arquiteto", "consultar_politica", "escrever_arquivo")
    auditor = sala.agente("auditor", "avaliar_politica", "rodar_checkov", "planejar_terraform")
    escrever = Task(
        description=(
            "Escreva o Terraform do balde de anexos da ouvidoria, chamado rio-manso-ouvidoria-anexos.\n"
            "1. Consulte a política sobre regiao e privacidade.\n"
            "2. Grave main.tf com: o bloco provider \"aws\" com a região; os recursos aws_s3_bucket, aws_s3_bucket_versioning, "
            "aws_s3_bucket_server_side_encryption_configuration (AES256) e aws_s3_bucket_public_access_block. "
            "Não escreva bloco terraform nem credenciais."
        ),
        expected_output="Uma frase dizendo que main.tf foi gravado e quais recursos ele cria.",
        agent=arquiteto,
        guardrail=exigir_arquivo(sala, "main.tf"),
    )
    auditar = Task(
        description=(
            "Audite o arquivo main.tf que o arquiteto gravou. Use as três ferramentas: avaliar_politica, rodar_checkov e planejar_terraform. "
            "Depois dê o veredito. Falha da política ou do Terraform reprova. Falha do Checkov vira recomendação."
        ),
        expected_output=(
            "Primeira linha: 'Veredito: aprovado' ou 'Veredito: reprovado'. Depois, uma linha para cada ferramenta com o que ela disse, "
            "e as recomendações do Checkov com o código de cada uma."
        ),
        agent=auditor,
        context=[escrever],
    )
    return Crew(agents=[arquiteto, auditor], tasks=[escrever, auditar])


def conferir(sala, resposta: str, passos: list[dict]) -> list[tuple[str, bool]]:
    usadas = {p["resumo"]: p["detalhe"]["resultado"] for p in passos if p["tipo"] == "ferramenta"}
    try:
        achados = politica.avaliar_terraform(sala.ler_arquivo("main.tf"))
    except ValueError:
        achados = [politica.Achado("arquivo", False, "não foi gravado")]
    plano = usadas.get("planejar_terraform", "")
    deve_passar = politica.aprovado(achados) and plano.startswith("validate")
    return [
        ("O arquivo passa na política da casa", politica.aprovado(achados)),
        ("O Terraform validou e planejou contra o LocalStack", plano.startswith("validate")),
        ("O auditor usou as três ferramentas", {"avaliar_politica", "rodar_checkov", "planejar_terraform"} <= set(usadas)),
        ("O veredito é o que as ferramentas mandam", ("veredito: aprovado" in resposta.lower()) == deve_passar and "veredito" in resposta.lower()),
    ]
