"""Conferência que o CrewAI roda no fim da tarefa. O modelo pequeno às vezes diz que gravou ou pediu algo sem ter feito.

Depois de duas devoluções a tarefa segue mesmo assim, e a falta aparece na conferência do laboratório.
"""

import re

VEZES = 2
CRIAR = re.compile(r"\b(criei|criad[oa]|registrei|registrad[oa]|abri|abert[oa]|enviei|enviad[oa]|fiz|feito)\b", re.IGNORECASE)
NEGAR = re.compile(r"\b(não|nenhum|sem)\b", re.IGNORECASE)


def diz_que_pediu(texto: str) -> bool:
    """Uma frase com "pedido" e um verbo de criar, sem negação."""
    frases = re.split(r"[.!?\n]+", texto)
    return any("pedido" in frase.lower() and CRIAR.search(frase) and not NEGAR.search(frase) for frase in frases)


def exigir_arquivo(sala, nome: str):
    def falta(texto: str) -> str | None:
        if (sala.pasta / nome).exists():
            return None
        return f"O arquivo {nome} não existe. Chame a ferramenta escrever_arquivo com o conteúdo inteiro e só depois responda."

    return _devolver(sala, falta, f"{nome} não foi gravado")


def exigir_pedido(sala, ferramenta: str, sempre: bool):
    """Com `sempre`, a tarefa só termina com um pedido. Sem ele, só cobra quando o texto diz que criou um."""
    def falta(texto: str) -> str | None:
        if sala.aprovacoes.listar(sala.execucao) or not (sempre or diz_que_pediu(texto)):
            return None
        return f"Nenhum pedido foi criado. Chame a ferramenta {ferramenta} e só depois responda."

    return _devolver(sala, falta, "nenhum pedido foi criado", "A equipe terminou sem criar um pedido, e o texto dela foi descartado. Nada mudou e nada espera aprovação.")


def _devolver(sala, falta, resumo: str, no_lugar: str | None = None):
    """`no_lugar` troca a resposta quando o modelo insiste. Quem lê não pode sair achando que um pedido existe."""
    feitas = 0

    def conferir(saida):
        nonlocal feitas
        aviso = falta(saida.raw)
        if aviso is None:
            return True, saida
        if feitas == VEZES:
            return True, no_lugar or saida
        feitas += 1
        sala.anotar("Conferência por código", "devolucao", f"Devolveu a tarefa: {resumo}", aviso=aviso)
        return False, aviso

    return conferir
