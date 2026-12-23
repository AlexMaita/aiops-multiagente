"""O painel de verdade, aberto pelo testador do Streamlit, sem navegador."""

import pytest
from streamlit.testing.v1 import AppTest

from apoio import corrigido
from nucleo.ambiente import BALDE, Ambiente
from nucleo.aprovacao import Aprovacoes
from nucleo.caminhos import ESTADO, RAIZ
from nucleo.trilha import Trilha
from painel import pecas

FOLGA_S = 60


@pytest.fixture
def painel():
    for nome in ("ambiente.json", "pedidos.db", "auditoria.jsonl"):
        (ESTADO / nome).unlink(missing_ok=True)
    return AppTest.from_file(str(RAIZ / "painel" / "app.py"), default_timeout=FOLGA_S).run()


def abrir(painel, aba):
    painel.session_state["aba"] = aba
    return painel.run()


def pedidos():
    return Aprovacoes(ESTADO / "pedidos.db", Trilha(ESTADO / "auditoria.jsonl"))


def test_abre_com_o_servico_parado_e_pedidos_na_mesa(painel):
    assert not painel.exception
    assert "1.72-alpine" in Ambiente(ESTADO / "ambiente.json").vigentes["segunda-via"]
    assert {pedido["estado"] for pedido in pedidos().listar()} == {"pendente"}


@pytest.mark.parametrize("aba", ["Laboratórios", "Baldes", "Políticas", "Conversa"])
def test_todas_as_abas_abrem(painel, aba):
    assert not abrir(painel, aba).exception


def test_aprovar_exige_nome_e_depois_traz_o_servico_de_volta(painel):
    aprovacoes = pedidos()
    pedido = aprovacoes.pedir("teste", "SRE de plantão", "aplicar manifesto", "segunda-via", corrigido(), "imagem errada")
    painel.run()
    painel.selectbox(key="pedido-escolhido").select(pedido["numero"]).run()
    painel.button(key=f"sim-operacao-{pedido['numero']}").click().run()
    assert painel.error and aprovacoes.ver(pedido["numero"])["estado"] == "pendente"
    painel.text_input(key=f"nome-operacao-{pedido['numero']}").input("Nara").run()
    painel.button(key=f"sim-operacao-{pedido['numero']}").click().run()
    assert not painel.exception
    assert aprovacoes.ver(pedido["numero"])["estado"] == "executado"
    assert Ambiente(ESTADO / "ambiente.json").vigentes["segunda-via"] == corrigido()


def test_conversa_cria_pedido_e_negar_mantem_o_balde(painel):
    abrir(painel, "Conversa")
    [apagar] = [botao for botao in painel.button if BALDE in botao.label]
    apagar.click().run()
    assert not painel.exception
    [pedido] = [p for p in pedidos().listar() if p["alvo"] == BALDE and not p["execucao"].startswith("gravada")]
    painel.text_input(key=f"nome-conversa-0-{pedido['numero']}").input("Nara").run()
    painel.button(key=f"nao-conversa-0-{pedido['numero']}").click().run()
    assert pedidos().ver(pedido["numero"])["estado"] == "negado"
    assert Ambiente(ESTADO / "ambiente.json").balde_existe


def test_avaliador_reprova_o_exemplo_aberto(painel):
    abrir(painel, "Políticas")
    painel.button(key="avaliar").click().run()
    assert "Reprovado em" in painel.error[0].value


def test_nome_de_balde_fora_do_padrao_e_recusado(painel):
    abrir(painel, "Baldes")
    painel.text_input[0].input("fotos").run()
    [botao] = [b for b in painel.button if b.label.startswith("Conferir")]
    botao.click().run()
    assert "Nome recusado" in painel.error[0].value


def test_rodar_laboratorio_pelo_painel_repete_a_gravacao(painel):
    abrir(painel, "Laboratórios")
    painel.button(key="rodar-1").click().run()
    assert not painel.exception
    assert any("com o mesmo resultado da gravação" in c.value for c in painel.caption)


def test_texto_do_modelo_nunca_vira_html_nem_link():
    texto = pecas.texto_do_modelo('<img src=x onerror=alert(1)> [clique](http://exemplo.test) ![x](http://exemplo.test/a.png)\n## Resumo\n**negrito** e `código`')
    assert "<img" not in texto and "<a" not in texto
    assert "<strong>Resumo</strong>" in texto and "<strong>negrito</strong>" in texto and "<code>código</code>" in texto
    perigoso = '"><script>alert(1)</script>'
    passo = {"quem": perigoso, "tipo": "ferramenta", "resumo": perigoso, "detalhe": {"argumentos": {"a": perigoso}, "resultado": perigoso}}
    assert "<script" not in pecas.linha_do_tempo([passo]) + pecas.fala(perigoso, perigoso) + pecas.tabela([perigoso], [[perigoso]]) + pecas.conferencia([{"item": perigoso, "passou": True}])
