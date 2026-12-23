"""Aba Laboratórios: texto, equipe, passos, arquivos e conferência de cada um."""

import streamlit as st

from nucleo.execucao import ler_gravada, pastas
from painel import pecas
from painel.sala_do_painel import rodar_equipe

LINGUAGENS = {"tf": "hcl", "yaml": "yaml", "yml": "yaml", "json": "json", "md": "markdown"}


def mostrar() -> None:
    gravadas = {numero: ler_gravada(numero) for numero in pastas()}
    numero = st.selectbox("Laboratório", list(gravadas), format_func=lambda n: _nome(n, gravadas[n]), key="laboratorio")
    # Sem o título, que já está na lista, e sem a última linha, que é para quem lê no GitHub.
    leia = (pastas()[numero] / "LEIA.md").read_text(encoding="utf-8").split("\n\n")
    st.markdown("\n\n".join(leia[1:-1]))
    if st.button("Rodar a equipe agora", key=f"rodar-{numero}", type="primary"):
        nova = rodar_equipe(numero)
        if nova:
            st.session_state[f"execucao-{numero}"] = nova
    execucao = st.session_state.get(f"execucao-{numero}") or gravadas[numero]
    if execucao is None:
        st.info("Ainda não há execução gravada deste laboratório.")
        return
    _execucao(execucao, gravadas[numero])


def _nome(numero: int, gravada: dict | None) -> str:
    if not gravada:
        return f"{numero}. {pastas()[numero].name[3:]}"
    certos = sum(item["passou"] for item in gravada["conferencia"])
    return f"{numero}. {gravada['titulo']} ({certos} de {len(gravada['conferencia'])} na conferência)"


def _execucao(execucao: dict, gravada: dict | None) -> None:
    if "gravado_em" in execucao:
        origem = f"Execução real gravada em {pecas.dia(execucao['gravado_em'])}"
    else:
        igual = gravada and (execucao["resposta"], execucao["arquivos"]) == (gravada["resposta"], gravada["arquivos"])
        origem = f"Rodada agora, {'com o mesmo resultado da gravação' if igual else 'com resultado diferente da gravação'}"
    st.caption(f"{origem}. Modelo {execucao['modelo']}, {execucao['uso']['chamadas']} idas, {execucao['uso']['tokens']} tokens.")
    esquerda, direita = st.columns(2, gap="large")
    with esquerda:
        st.markdown("#### Passos")
        pecas.html(pecas.linha_do_tempo(execucao["passos"]))
    with direita:
        st.markdown("#### Resposta")
        pecas.html(pecas.texto_do_modelo(execucao["resposta"]))
        st.markdown("#### Conferência por código")
        pecas.html(pecas.conferencia(execucao["conferencia"]))
    for nome, conteudo in execucao["arquivos"].items():
        with st.expander(f"Arquivo {nome}"):
            st.code(conteudo, language=LINGUAGENS.get(nome.split(".")[-1]), wrap_lines=True, height=360)
