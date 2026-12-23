"""Diferença entre dois manifestos, usada pelo agente e pela pessoa que aprova."""

import difflib


def diferenca(antes: str, depois: str) -> str:
    linhas = difflib.unified_diff(antes.splitlines(), depois.splitlines(), lineterm="", n=1)
    return "\n".join(linha for linha in linhas if not linha.startswith(("---", "+++", "@@"))) or "Nenhuma linha muda."
