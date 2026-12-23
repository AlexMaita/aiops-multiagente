"""Escrever arquivo e auditar Terraform: Checkov, política da casa e plano contra o LocalStack."""

import json
import re

from nucleo import politica
from nucleo.caminhos import INFRA, gravar_saida

LIGACAO_LOCAL = "local_override.tf"
MOSTRAR_FALHAS = 10


def escrever_arquivo(sala, nome: str, conteudo: str) -> str:
    """Grava um arquivo na pasta de saída. O nome é simples, como main.tf, e o conteúdo é o arquivo inteiro."""
    gravar_saida(sala.pasta, nome, conteudo)
    return f"{nome} gravado com {len(conteudo.splitlines())} linhas."


def avaliar_politica(sala, arquivo: str) -> str:
    """Confere um arquivo .tf já gravado com as regras da casa: região, nome, privacidade, tamanho e rede."""
    return politica.resumir(politica.avaliar_terraform(sala.ler_arquivo(arquivo)))


def rodar_checkov(sala, arquivo: str) -> str:
    """Roda o Checkov em um arquivo .tf já gravado e devolve o que passou e o que falhou."""
    saida = sala.containers.rodar("checkov", {"main.tf": sala.ler_arquivo(arquivo)})
    if saida.codigo != 0:
        return f"O Checkov não terminou: {saida.texto[-400:]}"
    return resumir_checkov(json.loads(saida.texto))


def resumir_checkov(relatorio: dict | list) -> str:
    """Sem recurso nenhum, o Checkov devolve só os totais, sem a lista de resultados."""
    if isinstance(relatorio, list):
        relatorio = relatorio[0]
    falhas = relatorio.get("results", {}).get("failed_checks", [])
    totais = relatorio.get("summary", relatorio)
    linhas = [f"{f['check_id']} em {f['resource']}: {f['check_name']}" for f in falhas[:MOSTRAR_FALHAS]]
    return "\n".join([f"Checkov: {totais['passed']} passaram, {totais['failed']} falharam.", *linhas])


def planejar_terraform(sala, arquivo: str) -> str:
    """Roda terraform validate e terraform plan contra o LocalStack em um arquivo .tf já gravado."""
    arquivos = {"main.tf": sala.ler_arquivo(arquivo), LIGACAO_LOCAL: (INFRA / "terraform" / LIGACAO_LOCAL).read_text(encoding="utf-8")}
    saida = sala.containers.rodar("terraform planejar", arquivos)
    return resumir_plano(saida.codigo, saida.texto)


def resumir_plano(codigo: int, texto: str) -> str:
    if codigo != 0:
        erros = [linha.strip(" │╷╵") for linha in texto.splitlines() if linha.strip(" │╷╵")]
        inicio = next((n for n, linha in enumerate(erros) if linha.startswith("Error")), 0)
        return "Terraform recusou o arquivo. " + " ".join(erros[inicio:inicio + 6])[:600]
    acoes = re.findall(r"^  # (.+)$", texto, re.MULTILINE)
    total = re.search(r"^(Plan: .+|No changes.*)$", texto, re.MULTILINE)
    return "\n".join(["validate: arquivo válido.", *acoes, total.group(1) if total else "O plano não mostrou o total."])


FERRAMENTAS = [escrever_arquivo, avaliar_politica, rodar_checkov, planejar_terraform]
