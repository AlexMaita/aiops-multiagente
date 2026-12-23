"""Aba Conversa: a equipe fala com o agente. O que ele pede para mudar vira um pedido, decidido aqui mesmo por uma pessoa."""

import streamlit as st

from nucleo import configuracao
from painel import pecas
from painel.pedidos import cartao, ultima_decisao
from painel.sala_do_painel import rodar_equipe, tem_crewai

CONVERSA = 6


def mostrar(sala) -> None:
    if not tem_crewai():
        st.info("Esta instalação só mostra as execuções gravadas. Para conversar, abra com python abrir.py.")
        return
    from nucleo.execucao import carregar

    historico = st.session_state.setdefault("conversa", [])
    st.write("Pergunte pelo portal ou peça uma remoção. Remover só acontece depois que você aprova o pedido.")
    with st.container(horizontal=True):
        prontas = [texto for texto in carregar(CONVERSA).PRONTAS if st.button(texto, key=f"pronta-{texto}")]
    if configuracao.LLM_BASE_URL:
        escrita = st.chat_input("Mensagem para a sala", max_chars=400)
    else:
        escrita = None
        st.caption("Sem modelo ligado, só as mensagens prontas têm resposta. Para escrever a sua, preencha o .env.")
    mensagem = escrita or (prontas[0] if prontas else None)
    if mensagem:
        execucao = rodar_equipe(CONVERSA, mensagem=mensagem, ambiente=sala.ambiente)
        if execucao:
            historico.append({"mensagem": mensagem, "execucao": execucao})
    ultima_decisao("conversa")
    for n, troca in reversed(list(enumerate(historico))):
        _troca(sala, n, troca)


def _troca(sala, n: int, troca: dict) -> None:
    execucao = troca["execucao"]
    with st.container(key=f"troca-{n}"):
        pecas.html(pecas.fala("Equipe", troca["mensagem"]) + pecas.texto_do_modelo(execucao["resposta"]) + pecas.linha_do_tempo(execucao["passos"]))
        for pedido in execucao["pedidos"]:
            atual = next((p for p in sala.aprovacoes.listar() if p["numero"] == pedido["numero"]), None)
            if atual:
                cartao(sala, atual, f"conversa-{n}")
