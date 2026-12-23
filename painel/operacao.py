"""Aba Operação: a parede com o estado do portal, a equipe do incidente, os pedidos e a trilha."""

import streamlit as st

from ferramentas.cluster import linhas_do_pod
from ferramentas.observabilidade import medidas, pronto
from nucleo import configuracao
from nucleo.ambiente import COM_MANIFESTO, SERVICOS
from nucleo.execucao import ler_gravada
from nucleo.trilha import primeira_linha_quebrada
from painel import pecas
from painel.pedidos import ROTULOS, cartao, ultima_decisao
from painel.sala_do_painel import comecar_de_novo, rodar_equipe

INTEGRADOR = 12
EQUIPE = ["Gerente da sala de controle", "SRE de plantão", "Analista de vulnerabilidades", "Analista de custos"]


def mostrar(sala) -> None:
    pedidos = sala.aprovacoes.listar()
    pendentes = [p for p in pedidos if p["estado"] == "pendente"]
    _parede(sala, len(pendentes))
    esquerda, direita = st.columns([3, 2], gap="large")
    with esquerda:
        _equipe()
    with direita:
        _mesa(sala, pedidos, pendentes)
    _trilha(sala)


def _parede(sala, pendentes: int) -> None:
    monitores, parados = [], []
    for numero, servico in enumerate(SERVICOS, start=1):
        no_ar = pronto(sala, servico["nome"])
        if not no_ar:
            parados.append(servico["titulo"])
        monitores.append(pecas.monitor(numero, servico, medidas(sala, servico["nome"]), _replicas(sala, servico["nome"]), no_ar))
    estado = f"{' e '.join(parados)} fora do ar desde 7h59" if parados else "Portal com movimento normal"
    espera = {0: "Nenhum pedido espera decisão", 1: "1 pedido espera uma pessoa"}.get(pendentes, f"{pendentes} pedidos esperam uma pessoa")
    pecas.html(pecas.aviso_da_via([estado, espera]) + pecas.parede(monitores))
    st.caption("Movimento, erro e resposta são simulados. A situação das réplicas foi lida de um cluster k3s de verdade.")


def _replicas(sala, nome: str) -> str:
    if nome not in COM_MANIFESTO:
        return "fora do cluster"
    linhas = [linha.split() for linha in linhas_do_pod(sala, nome)]
    return ", ".join(f"réplica {pronta}, {situacao}" for _, pronta, situacao, *_ in linhas)


def _equipe() -> None:
    st.subheader("Incidente em três frentes")
    st.write("O gerente recebe os três problemas, delega cada um e junta os relatos. O CrewAI chama isso de processo hierárquico.")
    execucao = st.session_state.get("integrador") or ler_gravada(INTEGRADOR)
    if execucao is None:
        st.info("Ainda não há execução gravada.")
        return
    passos = execucao["passos"]
    if st.button("Rodar a equipe agora", key="rodar-integrador"):
        nova = rodar_equipe(INTEGRADOR)
        if nova:
            st.session_state["integrador"] = nova
            st.rerun()
    if "gravado_em" in execucao:
        origem = f"Gravada em {pecas.dia(execucao['gravado_em'])}, com {execucao['modelo']}"
    else:
        origem = f"Rodada agora, com {'' if configuracao.LLM_BASE_URL else 'as respostas gravadas do '}{execucao['modelo']}"
    st.caption(f"{origem}. {execucao['uso']['chamadas']} idas ao modelo, {execucao['uso']['segundos']:.0f} s de modelo.")
    ate = st.slider("Ver até o passo", 1, len(passos), len(passos), key=f"passo-{execucao['execucao']}")
    pecas.html(pecas.mesas(EQUIPE, _com_a_tarefa(passos[:ate])) + pecas.linha_do_tempo(passos, ate))
    if ate == len(passos):
        st.markdown("#### Relatório do gerente")
        pecas.html(pecas.texto_do_modelo(execucao["resposta"]))
        st.markdown("#### Conferência por código")
        pecas.html(pecas.conferencia(execucao["conferencia"]))


def _com_a_tarefa(passos: list[dict]) -> str:
    ultimo = passos[-1]
    return ultimo["detalhe"]["para"] if ultimo["tipo"] == "delegacao" else ultimo["quem"]


def _mesa(sala, pedidos: list[dict], pendentes: list[dict]) -> None:
    st.subheader("Espera aprovação")
    ultima_decisao("operacao")
    if pendentes:
        nomes = {p["numero"]: f"{p['numero']}. {p['acao']} em {p['alvo']}" for p in pendentes}
        escolhido = st.selectbox("Pedido", list(nomes), format_func=nomes.get, key="pedido-escolhido")
        cartao(sala, next(p for p in pendentes if p["numero"] == escolhido), "operacao")
    else:
        st.write("Nada na mesa. Rode uma equipe ou peça uma remoção na conversa.")
    decididos = [p for p in pedidos if p["estado"] != "pendente"]
    if decididos:
        st.markdown("#### Decididos")
        linhas = [[p["numero"], f"{p['acao']} em {p['alvo']}", ROTULOS.get(p["estado"], p["estado"]), p["pessoa"] or ""] for p in decididos]
        pecas.html(pecas.tabela(["Pedido", "Ação", "Situação", "Quem decidiu"], linhas))
    if st.button("Voltar o portal ao começo", key="recomecar"):
        comecar_de_novo(sala)
        st.session_state.pop("ultima_decisao", None)
        st.rerun()


def _trilha(sala) -> None:
    linhas = sala.trilha.ler()
    st.subheader("Trilha de auditoria")
    quebrada = primeira_linha_quebrada(linhas)
    if quebrada:
        st.error(f"A trilha foi alterada: a linha {quebrada} não confere com a anterior.")
    else:
        st.caption(f"Linhas na trilha: {len(linhas)}. Cada uma guarda o SHA-256 da anterior, e a corrente confere.")
    recentes = [[l["n"], l["quando"].replace("T", " "), l["quem"], l["resumo"]] for l in reversed(linhas[-8:])]
    pecas.html(pecas.tabela(["Linha", "Quando", "Quem", "O que"], recentes))
