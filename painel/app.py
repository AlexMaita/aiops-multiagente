"""Painel da sala de controle. Abra com `python abrir.py`."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import streamlit as st  # noqa: E402

from nucleo import configuracao  # noqa: E402
from painel import baldes, conversa, laboratorios, operacao, politicas  # noqa: E402
from painel.sala_do_painel import abrir_sala  # noqa: E402

st.set_page_config(page_title="Sala de controle de Rio Manso", page_icon=str(RAIZ / "painel" / "icone.svg"), layout="wide")
st.html(RAIZ / "painel" / "estilo.css")

modelo = f"Modelo ligado: {configuracao.LLM_MODEL}." if configuracao.LLM_BASE_URL else f"Demonstração: respostas do {configuracao.LLM_MODEL} gravadas."
ferramentas = "Ferramentas nos containers." if configuracao.FERRAMENTAS_AO_VIVO else "Saídas de container gravadas."
st.html(
    '<div class="topo"><h1>Sala de controle <span>Portal do Cidadão de Rio Manso</span></h1>'
    f"<p>{modelo} {ferramentas} Regras, equipes e aprovação rodam agora.</p></div>"
)

sala = abrir_sala()
abas = st.tabs(["Operação", "Laboratórios", "Baldes", "Políticas", "Conversa"], on_change="rerun", key="aba")
conteudos = [lambda: operacao.mostrar(sala), laboratorios.mostrar, lambda: baldes.mostrar(sala), politicas.mostrar, lambda: conversa.mostrar(sala)]
for aba, mostrar in zip(abas, conteudos):
    if aba.open:
        with aba:
            mostrar()
