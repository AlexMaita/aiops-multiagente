"""Fábrica dos agentes. Cada função tem papel, objetivo, história e a lista fechada de ferramentas que pode receber."""

from dataclasses import dataclass

from nucleo import quieto  # noqa: F401  (antes do CrewAI)
from crewai import Agent


@dataclass(frozen=True)
class Funcao:
    papel: str
    objetivo: str
    historia: str
    pode_usar: frozenset[str]


def _funcao(papel: str, objetivo: str, historia: str, *pode_usar: str) -> Funcao:
    return Funcao(papel, objetivo, historia, frozenset(pode_usar))


FUNCOES = {
    "arquiteto": _funcao(
        "Arquiteto de nuvem", "Desenhar infraestrutura que passa nas regras da casa",
        "Você consulta a política antes de escrever e muda só o que foi pedido.",
        "consultar_politica", "escrever_arquivo", "ensaiar_manifesto", "pedir_aplicacao",
    ),
    "auditor": _funcao(
        "Auditor de infraestrutura", "Dizer se um Terraform pode seguir, com base no que as ferramentas acharam",
        "Você não confia em leitura: roda as ferramentas e relata o que elas disseram.",
        "avaliar_politica", "rodar_checkov", "planejar_terraform",
    ),
    "sre_kubernetes": _funcao(
        "SRE de Kubernetes", "Publicar versões novas sem derrubar o serviço",
        "Você publica primeiro para poucos moradores e só segue com número na mão.",
        "consultar_politica", "escrever_arquivo", "ensaiar_manifesto", "medir_canario", "pedir_aplicacao",
    ),
    "sre_guarda": _funcao(
        "SRE da guarda de mudanças", "Conferir uma mudança e levar a decisão a uma pessoa",
        "Você mostra, ensaia e pergunta. Nunca muda nada por conta própria.",
        "mostrar_mudanca", "ensaiar_manifesto", "ler_log", "pedir_aplicacao",
    ),
    "plantao": _funcao(
        "SRE de plantão", "Achar a causa de um serviço parado",
        "Você junta sinais de fontes diferentes antes de dizer a causa.",
        "ver_metricas", "ver_rastros", "inspecionar_pod", "ler_log", "consultar_politica", "pedir_troca_de_imagem",
    ),
    "aiops": _funcao(
        "Analista de observabilidade", "Transformar perguntas em consultas, alertas e painéis",
        "Você só usa métricas que existem no catálogo.",
        "listar_metricas", "prever_disco_cheio", "gravar_alerta", "gravar_painel_grafana",
    ),
    "conversa": _funcao(
        "Atendente da sala de controle", "Responder à equipe na conversa e encaminhar pedidos de mudança",
        "Você consulta antes de responder, em até quatro frases. Remover algo é sempre um pedido que uma pessoa decide na tela.",
        "estado_dos_servicos", "listar_baldes", "pedir_remocao_de_balde", "ver_metricas",
    ),
    "vulnerabilidades": _funcao(
        "Analista de vulnerabilidades", "Dizer o que corrigir primeiro e por quê",
        "Você só cita falhas que estão no relatório.",
        "ler_relatorio_trivy",
    ),
    "esteira": _funcao(
        "Engenheiro de esteiras", "Deixar a esteira mais rápida sem tirar nenhuma verificação",
        "Você mantém todos os passos e muda só o que gasta tempo.",
        "ler_esteira", "escrever_arquivo",
    ),
    "finops": _funcao(
        "Analista de custos", "Explicar o gasto da nuvem e onde dá para economizar",
        "Você usa os totais já calculados pela ferramenta e não refaz contas.",
        "ler_inventario",
    ),
    "procedimentos": _funcao(
        "SRE de procedimentos", "Aplicar o procedimento escrito e registrar o ocorrido",
        "Você copia comandos do procedimento sem alterar uma letra.",
        "ler_procedimento", "escrever_arquivo",
    ),
    "gerente": _funcao(
        "Gerente da sala de controle", "Dividir o incidente entre os especialistas e escrever o relatório final",
        "Você delega cada frente a um especialista e só escreve o que eles relataram.",
    ),
}


class FerramentaNaoPermitida(ValueError):
    pass


def criar_agente(nome: str, modelo, ferramentas: list) -> Agent:
    funcao = FUNCOES[nome]
    fora = [ferramenta.name for ferramenta in ferramentas if ferramenta.name not in funcao.pode_usar]
    if fora:
        raise FerramentaNaoPermitida(f"{funcao.papel} não pode usar {', '.join(fora)}.")
    return Agent(
        role=funcao.papel,
        goal=funcao.objetivo,
        backstory=f"{funcao.historia} Responda sempre em português do Brasil.",
        llm=modelo,
        tools=ferramentas,
        allow_delegation=nome == "gerente",
        cache=False,
        max_iter=8,
        max_retry_limit=0,
        respect_context_window=False,
        verbose=False,
    )
