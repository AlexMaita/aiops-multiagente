"""O estado que o painel divide entre as abas: a sala, o ambiente guardado em disco e quem pode rodar equipe agora."""

import importlib.util
import threading

import streamlit as st

from nucleo.ambiente import Ambiente
from nucleo.caminhos import ESTADO
from nucleo.containers import Containers
from nucleo.execucao import ler_gravada, pastas
from nucleo.gravacoes import SemGravacao
from nucleo.sala import Sala


@st.cache_resource
def trava_de_execucao() -> threading.Lock:
    return threading.Lock()


def abrir_sala() -> Sala:
    sala = Sala("painel", ESTADO, Containers(), Ambiente(ESTADO / "ambiente.json"))
    if not (ESTADO / "ambiente.json").exists():
        comecar_de_novo(sala)
    return sala


def comecar_de_novo(sala: Sala) -> None:
    """Volta o portal à situação inicial e traz para a mesa os pedidos que as equipes deixaram nas execuções gravadas."""
    sala.aprovacoes.esvaziar()
    inicial = Ambiente()
    sala.ambiente.vigentes, sala.ambiente.balde_existe = inicial.vigentes, True
    sala.ambiente.guardar()
    sala.anotar("Painel", "inicio", "Portal na situação inicial")
    for numero in reversed(pastas()):
        gravada = ler_gravada(numero)
        for p in gravada["pedidos"] if gravada and numero != 6 else []:
            sala.aprovacoes.pedir(f"gravada-{numero:02}", p["quem"], p["acao"], p["alvo"], p["conteudo"], p["motivo"])


def tem_crewai() -> bool:
    return importlib.util.find_spec("crewai") is not None


def rodar_equipe(numero: int, **opcoes) -> dict | None:
    """Roda a equipe agora, com a resposta gravada ou com o modelo do .env. Os erros viram aviso na tela."""
    if not tem_crewai():
        st.info("Esta instalação só mostra as execuções gravadas. Para rodar as equipes, abra com python abrir.py.")
        return None
    trava = trava_de_execucao()
    if not trava.acquire(blocking=False):
        st.warning("Outra equipe está rodando. Espere ela terminar e tente de novo.")
        return None
    try:
        with st.spinner("A equipe está trabalhando. A primeira vez demora alguns segundos a mais, para carregar o CrewAI."):
            from nucleo.execucao import rodar
            from nucleo.modelo import ErroDoModelo, ModeloDaSala

            try:
                return rodar(numero, ModeloDaSala(), Containers(), **opcoes)
            except (SemGravacao, ErroDoModelo) as erro:
                st.warning(str(erro))
                return None
    finally:
        trava.release()
