"""A sala junta o que uma execução precisa: modelo, containers, ambiente, trilha, pedidos e a pasta de saída."""

from pathlib import Path

from nucleo.ambiente import Ambiente
from nucleo.aprovacao import Aprovacoes
from nucleo.caminhos import ESTADO, caminho_de_saida
from nucleo.containers import Containers
from nucleo.trilha import Trilha


class Sala:
    def __init__(self, execucao: str, estado: Path = ESTADO, containers: Containers | None = None, ambiente: Ambiente | None = None, modelo=None):
        self.execucao = execucao
        self.pasta = Path(estado) / "saidas" / execucao
        self.trilha = Trilha(Path(estado) / "auditoria.jsonl")
        self.aprovacoes = Aprovacoes(Path(estado) / "pedidos.db", self.trilha)
        self.containers = containers or Containers()
        self.ambiente = ambiente or Ambiente()
        self.modelo = modelo

    def anotar(self, quem: str, tipo: str, resumo: str, **detalhe) -> dict:
        return self.trilha.anotar(self.execucao, quem, tipo, resumo, **detalhe)

    def agente(self, nome: str, *ferramentas: str):
        from ferramentas.montagem import montar
        from nucleo.agentes import FUNCOES, criar_agente

        return criar_agente(nome, self.modelo, montar(self, FUNCOES[nome].papel, ferramentas))

    def ler_arquivo(self, nome: str) -> str:
        """Lê só o que os agentes gravaram nesta execução."""
        caminho = caminho_de_saida(self.pasta, nome)
        if not caminho.is_file():
            raise ValueError(f"O arquivo {nome} ainda não foi gravado.")
        return caminho.read_text(encoding="utf-8")
