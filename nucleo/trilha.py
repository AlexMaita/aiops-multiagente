"""Trilha de auditoria: uma linha JSON por acontecimento, cada uma presa à anterior por um resumo SHA-256."""

import datetime
import hashlib
import json
import threading
from pathlib import Path

INICIO = "0" * 64


def selar(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def selo_da_linha(linha: dict) -> str:
    sem_selo = {campo: valor for campo, valor in linha.items() if campo != "selo"}
    return selar(json.dumps(sem_selo, ensure_ascii=False, sort_keys=True))


class Trilha:
    def __init__(self, caminho: Path):
        self.caminho = Path(caminho)
        self._trava = threading.Lock()

    def anotar(self, execucao: str, quem: str, tipo: str, resumo: str, **detalhe) -> dict:
        with self._trava:
            linhas = self.ler()
            linha = {
                "n": len(linhas) + 1,
                "quando": datetime.datetime.now().isoformat(timespec="seconds"),
                "execucao": execucao,
                "quem": quem,
                "tipo": tipo,
                "resumo": resumo,
                "detalhe": detalhe,
                "anterior": linhas[-1]["selo"] if linhas else INICIO,
            }
            linha["selo"] = selo_da_linha(linha)
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            with self.caminho.open("a", encoding="utf-8", newline="\n") as arquivo:
                arquivo.write(json.dumps(linha, ensure_ascii=False) + "\n")
            return linha

    def ler(self, execucao: str | None = None) -> list[dict]:
        if not self.caminho.exists():
            return []
        linhas = [json.loads(texto) for texto in self.caminho.read_text(encoding="utf-8").splitlines() if texto]
        return [linha for linha in linhas if execucao in (None, linha["execucao"])]


def primeira_linha_quebrada(linhas: list[dict]) -> int | None:
    """Número da primeira linha editada, retirada do meio ou trocada de lugar. Corte no fim do arquivo não aparece."""
    anterior = INICIO
    for linha in linhas:
        if linha["anterior"] != anterior or selo_da_linha(linha) != linha["selo"]:
            return linha["n"]
        anterior = linha["selo"]
    return None
