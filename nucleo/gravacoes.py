"""Arquivo de gravações: guarda cada resposta na hora e devolve a mesma resposta para o mesmo pedido."""

import datetime
import hashlib
import json
import os
import threading
from pathlib import Path


class SemGravacao(Exception):
    pass


def chave_de(pedido) -> str:
    return hashlib.sha256(json.dumps(pedido, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]


class Gravacoes:
    def __init__(self, caminho: Path):
        self.caminho = Path(caminho)
        self._trava = threading.Lock()
        self.itens = json.loads(self.caminho.read_text(encoding="utf-8")) if self.caminho.exists() else {}

    def buscar(self, chave: str) -> dict | None:
        return self.itens.get(chave)

    def guardar(self, chave: str, item: dict) -> None:
        with self._trava:
            self.itens[chave] = {"gravado_em": str(datetime.date.today()), **item}
            texto = json.dumps(self.itens, ensure_ascii=False, indent=1) + "\n"
            # Troca o arquivo inteiro de uma vez: uma queda no meio não perde o que já estava gravado.
            provisorio = self.caminho.with_suffix(".parcial")
            provisorio.write_text(texto, encoding="utf-8", newline="\n")
            os.replace(provisorio, self.caminho)
