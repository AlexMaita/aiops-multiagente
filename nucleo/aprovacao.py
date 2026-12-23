"""Pedidos de mudança. O agente só consegue criar um pedido; aprovar e executar são chamados pelo painel."""

import sqlite3
from contextlib import closing
from pathlib import Path

from nucleo.trilha import Trilha, selar


class AprovacaoRecusada(Exception):
    pass


TABELA = """
CREATE TABLE IF NOT EXISTS pedidos (
  numero INTEGER PRIMARY KEY,
  execucao TEXT NOT NULL, quem TEXT NOT NULL,
  acao TEXT NOT NULL, alvo TEXT NOT NULL, motivo TEXT NOT NULL,
  conteudo TEXT NOT NULL, selo TEXT NOT NULL,
  estado TEXT NOT NULL DEFAULT 'pendente',
  pessoa TEXT, selo_aprovado TEXT, resultado TEXT
)"""


class Aprovacoes:
    def __init__(self, caminho: Path, trilha: Trilha):
        self.caminho = Path(caminho)
        self.trilha = trilha
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._abrir()) as banco, banco:
            banco.execute(TABELA)

    def _abrir(self) -> sqlite3.Connection:
        banco = sqlite3.connect(self.caminho, timeout=10)
        banco.row_factory = sqlite3.Row
        return banco

    def pedir(self, execucao: str, quem: str, acao: str, alvo: str, conteudo: str, motivo: str) -> dict:
        """Guarda uma cópia do conteúdo. Um pedido igual que ainda espera decisão é devolvido em vez de duplicado."""
        selo = selar(conteudo)
        with closing(self._abrir()) as banco, banco:
            igual = banco.execute(
                "SELECT numero FROM pedidos WHERE estado = 'pendente' AND execucao = ? AND acao = ? AND alvo = ? AND selo = ?",
                (execucao, acao, alvo, selo),
            ).fetchone()
            numero = igual["numero"] if igual else banco.execute(
                "INSERT INTO pedidos (execucao, quem, acao, alvo, motivo, conteudo, selo) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (execucao, quem, acao, alvo, motivo, conteudo, selo),
            ).lastrowid
        if not igual:
            self.trilha.anotar(execucao, quem, "pedido", f"Pediu para {acao} em {alvo}", numero=numero, selo_do_conteudo=selo, motivo=motivo)
        return self.ver(numero)

    def ver(self, numero: int) -> dict:
        with closing(self._abrir()) as banco:
            linha = banco.execute("SELECT * FROM pedidos WHERE numero = ?", (numero,)).fetchone()
        if linha is None:
            raise AprovacaoRecusada(f"O pedido {numero} não existe.")
        return dict(linha)

    def listar(self, execucao: str | None = None) -> list[dict]:
        with closing(self._abrir()) as banco:
            linhas = banco.execute("SELECT * FROM pedidos ORDER BY numero").fetchall()
        return [dict(linha) for linha in linhas if execucao in (None, linha["execucao"])]

    def esvaziar(self) -> None:
        """Recomeça a demonstração. A trilha não é apagada."""
        with closing(self._abrir()) as banco, banco:
            banco.execute("DELETE FROM pedidos")

    def decidir(self, numero: int, aprovar: bool, pessoa: str, selo_visto: str) -> dict:
        """`selo_visto` é o do conteúdo que estava na tela. Se não for o do pedido, a pessoa leu outra coisa."""
        pessoa = pessoa.strip()
        if not pessoa:
            raise AprovacaoRecusada("Escreva o nome de quem está decidindo.")
        pedido = self.ver(numero)
        if selar(pedido["conteudo"]) != selo_visto:
            raise AprovacaoRecusada("O conteúdo do pedido não é o que estava na tela. Leia de novo antes de decidir.")
        novo = "aprovado" if aprovar else "negado"
        with closing(self._abrir()) as banco, banco:
            mudou = banco.execute(
                "UPDATE pedidos SET estado = ?, pessoa = ?, selo_aprovado = ? WHERE numero = ? AND estado = 'pendente'",
                (novo, pessoa, selo_visto if aprovar else None, numero),
            ).rowcount
        if not mudou:
            raise AprovacaoRecusada(f"O pedido {numero} já foi decidido.")
        self.trilha.anotar(pedido["execucao"], pessoa, "decisao", f"Pedido {numero} {novo}", numero=numero, selo_do_conteudo=selo_visto)
        return self.ver(numero)

    def executar(self, numero: int, fazer) -> dict:
        """Roda `fazer(pedido)` uma única vez, e só se o conteúdo ainda for o que a pessoa aprovou."""
        pedido = self.ver(numero)
        with closing(self._abrir()) as banco, banco:
            mudou = banco.execute("UPDATE pedidos SET estado = 'executando' WHERE numero = ? AND estado = 'aprovado'", (numero,)).rowcount
        if not mudou:
            raise AprovacaoRecusada(f"O pedido {numero} não está aprovado (estado: {pedido['estado']}).")
        if selar(pedido["conteudo"]) != pedido["selo_aprovado"]:
            self._encerrar(pedido, "recusado", "O conteúdo mudou depois da aprovação.")
            raise AprovacaoRecusada("O conteúdo mudou depois da aprovação. Nada foi executado.")
        try:
            resultado = fazer(pedido)
        except Exception as erro:
            self._encerrar(pedido, "falhou", str(erro))
            raise
        self._encerrar(pedido, "executado", resultado)
        return self.ver(numero)

    def _encerrar(self, pedido: dict, estado: str, resultado: str) -> None:
        with closing(self._abrir()) as banco, banco:
            banco.execute("UPDATE pedidos SET estado = ?, resultado = ? WHERE numero = ?", (estado, resultado, pedido["numero"]))
        self.trilha.anotar(pedido["execucao"], "código", "execucao", f"Pedido {pedido['numero']}: {estado}", numero=pedido["numero"], resultado=resultado)
