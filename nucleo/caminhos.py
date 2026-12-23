"""Pastas do projeto e a conferência de tudo o que um agente quer gravar em disco."""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "dados"
INFRA = RAIZ / "infra"
LABORATORIOS = RAIZ / "laboratorios"
GRAVACOES = RAIZ / "gravacoes"
ESTADO = Path(os.environ.get("PASTA_DE_ESTADO") or RAIZ / "estado").resolve()

EXTENSOES = {".tf", ".yaml", ".yml", ".json", ".md"}
TAMANHO_MAXIMO = 64_000
NOMES_DO_WINDOWS = {"con", "prn", "aux", "nul", *(f"{p}{n}" for p in ("com", "lpt") for n in range(1, 10))}


class CaminhoRecusado(ValueError):
    pass


def caminho_de_saida(pasta: Path, nome: str) -> Path:
    """Aceita só um nome de arquivo simples dentro da pasta. Subpasta, `..`, unidade e atalho são recusados."""
    if not nome or len(nome) > 80 or any(sinal in nome for sinal in '/\\:\0*?"<>|') or nome.startswith("."):
        raise CaminhoRecusado(f"Nome recusado: {nome!r}. Use só um nome de arquivo, como main.tf.")
    if Path(nome).suffix.lower() not in EXTENSOES:
        raise CaminhoRecusado(f"Extensão recusada em {nome!r}. Aceitas: {', '.join(sorted(EXTENSOES))}.")
    if nome.split(".")[0].lower() in NOMES_DO_WINDOWS:
        raise CaminhoRecusado(f"Nome reservado do Windows: {nome!r}.")
    destino = pasta / nome
    if destino.is_symlink() or destino.resolve().parent != pasta.resolve():
        raise CaminhoRecusado(f"{nome!r} aponta para fora da pasta de saída.")
    return destino


def gravar_saida(pasta: Path, nome: str, conteudo: str) -> Path:
    destino = caminho_de_saida(pasta, nome)
    if len(conteudo.encode("utf-8")) > TAMANHO_MAXIMO:
        raise CaminhoRecusado(f"Conteúdo grande demais: o limite é {TAMANHO_MAXIMO} bytes.")
    pasta.mkdir(parents=True, exist_ok=True)
    destino.write_text(conteudo, encoding="utf-8", newline="\n")
    return destino
