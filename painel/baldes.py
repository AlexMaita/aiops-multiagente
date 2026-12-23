"""Aba Baldes: boto3 contra o LocalStack quando ele está ligado, e a listagem gravada quando não está."""

import streamlit as st

from nucleo import baldes, politica
from painel import pecas

COLUNAS = ["Balde", "Privado", "Versionado", "Criptografado", "Objetos"]


def mostrar(sala) -> None:
    s3 = baldes.cliente()
    with st.spinner("Procurando o LocalStack em 127.0.0.1:4286."):
        ligado = baldes.ligado(s3)
    if ligado:
        st.caption("LocalStack ligado em 127.0.0.1:4286. Esta lista vem dele agora.")
        lista = baldes.listar(s3)
    else:
        gravada = baldes.ler_gravada(sala.ambiente.balde_existe)
        st.caption(f"LocalStack desligado. Lista real gravada em {pecas.dia(gravada['gravado_em'] or 'sem data')}. Para ligar: python abrir.py subir localstack")
        lista = gravada["baldes"]
    linhas = [[b["nome"], *("sim" if b[c] else "não" for c in ("privado", "versionado", "criptografado")), b["objetos"]] for b in lista]
    pecas.html(pecas.tabela(COLUNAS, linhas) if linhas else "<p>Nenhum balde.</p>")
    _novo(s3, ligado)


def _novo(s3, ligado: bool) -> None:
    st.subheader("Criar um balde")
    with st.form("novo-balde", border=False):
        nome = st.text_input("Nome", placeholder="rio-manso-ouvidoria-anexos", max_chars=63).strip()
        enviado = st.form_submit_button("Conferir e criar" if ligado else "Conferir o nome")
    if not enviado:
        return
    if not politica.NOME_DE_BALDE.fullmatch(nome):
        st.error(f"Nome recusado. {politica.TEXTOS['nome']}")
    elif not ligado:
        st.success("O nome passa na política. Com o LocalStack ligado, o balde seria criado privado, versionado e criptografado.")
    else:
        try:
            baldes.criar(s3, nome)
        except baldes.BaldeRecusado as erro:
            st.error(str(erro))
        else:
            st.rerun()
