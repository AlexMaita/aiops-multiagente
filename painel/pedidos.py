"""O cartão de aprovação. É o único lugar da tela que chama `acoes.decidir`."""

import streamlit as st

from ferramentas.mudanca import diferenca
from nucleo import acoes
from nucleo.aprovacao import AprovacaoRecusada
from nucleo.gravacoes import SemGravacao
from painel.pecas import esc, html

ROTULOS = {"pendente": "espera você", "executado": "aprovado e executado", "negado": "negado", "falhou": "aprovado, mas falhou", "recusado": "recusado pelo código"}


def cartao(sala, pedido: dict, lugar: str) -> None:
    chave = f"{lugar}-{pedido['numero']}"
    with st.container(border=True, key=f"pedido-{chave}"):
        html(
            f'<div class="pedido"><h4>Pedido {pedido["numero"]}: {esc(pedido["acao"])} em {esc(pedido["alvo"])}</h4>'
            f'<p>{esc(pedido["quem"])} pediu. Motivo: {esc(pedido["motivo"])}</p></div>'
        )
        if pedido["alvo"] in sala.ambiente.vigentes:
            st.caption("O que muda em relação ao que está no ar")
            st.code(diferenca(sala.ambiente.vigentes[pedido["alvo"]], pedido["conteudo"]), language="diff", wrap_lines=True)
        with st.expander("Conteúdo completo que será executado"):
            st.code(pedido["conteudo"], language="yaml", wrap_lines=True, height=280)
            st.caption(f"Selo do conteúdo: {pedido['selo'][:16]}")
        if pedido["estado"] != "pendente":
            st.write(f"Situação: {ROTULOS.get(pedido['estado'], pedido['estado'])}.")
            return
        pessoa = st.text_input("Quem decide", key=f"nome-{chave}", placeholder="Seu nome", max_chars=60)
        with st.container(horizontal=True):
            sim = st.button("Aprovar e executar", key=f"sim-{chave}", type="primary")
            nao = st.button("Negar", key=f"nao-{chave}")
        if sim or nao:
            _decidir(sala, pedido, sim, pessoa, lugar)


def _decidir(sala, pedido: dict, aprovar: bool, pessoa: str, lugar: str) -> None:
    try:
        feito = acoes.decidir(sala, pedido["numero"], aprovar, pessoa, pedido["selo"])
    except (AprovacaoRecusada, acoes.AcaoFalhou, SemGravacao, ValueError) as erro:
        st.error(str(erro))
        return
    st.session_state["ultima_decisao"] = {**feito, "aba": lugar.split("-")[0]}
    st.rerun()


def ultima_decisao(aba: str) -> None:
    feito = st.session_state.get("ultima_decisao")
    if not feito or feito["aba"] != aba:
        return
    if feito["estado"] == "executado":
        st.success(f"Pedido {feito['numero']} aprovado por {feito['pessoa']} e executado.")
        st.code(feito["resultado"], language=None, wrap_lines=True)
    else:
        st.info(f"Pedido {feito['numero']} negado por {feito['pessoa']}. Nada mudou.")
