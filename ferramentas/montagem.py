"""Ferramentas dos agentes. `montar` cria só as pedidas pelo nome, já presas à sala e a quem vai usar."""

import functools
import inspect

from nucleo import quieto  # noqa: F401  (antes do CrewAI)
from crewai.tools import tool

from ferramentas import cluster, infra, leitura, observabilidade
from nucleo.gravacoes import SemGravacao

FUNCOES = {funcao.__name__: funcao for modulo in (leitura, infra, cluster, observabilidade) for funcao in modulo.FERRAMENTAS}


USOS_POR_FERRAMENTA = 6


def montar(sala, quem: str, nomes) -> list:
    """O limite de usos tem dois efeitos: segura um agente em laço e faz o CrewAI rodar as ferramentas em ordem.

    Sem ele, duas chamadas na mesma resposta rodam em paralelo, e o ensaio pode ler o arquivo antes de ele ser gravado.
    """
    return [tool(max_usage_count=USOS_POR_FERRAMENTA)(_vigiar(sala, quem, FUNCOES[nome])) for nome in nomes]


def _vigiar(sala, quem: str, funcao):
    """Esconde a sala do modelo, anota cada uso na trilha e transforma recusa em texto que o agente consegue ler."""
    assinatura = inspect.signature(funcao)
    visiveis = [parametro for nome, parametro in assinatura.parameters.items() if nome not in ("sala", "quem")]

    @functools.wraps(funcao)
    def vigiada(**argumentos):
        try:
            resultado = funcao(sala=sala, **({"quem": quem} if "quem" in assinatura.parameters else {}), **argumentos)
        except ValueError as erro:
            resultado = f"Recusado: {erro}"
        except SemGravacao as erro:
            # Sem a saída da ferramenta não há o que o agente ler. A execução para em vez de seguir com um texto de erro.
            sala.modelo.parar(erro)
            raise
        sala.anotar(quem, "ferramenta", funcao.__name__, argumentos=argumentos, resultado=resultado)
        return resultado

    del vigiada.__wrapped__
    vigiada.__signature__ = assinatura.replace(parameters=visiveis)
    vigiada.__annotations__ = {nome: tipo for nome, tipo in funcao.__annotations__.items() if nome not in ("sala", "quem")}
    return vigiada
