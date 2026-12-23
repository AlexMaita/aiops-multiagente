import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from nucleo.aprovacao import AprovacaoRecusada
from nucleo.trilha import selar


@pytest.fixture
def pedido(sala):
    return sala.aprovacoes.pedir("teste", "SRE", "aplicar manifesto", "segunda-via", "conteúdo exato", "voltar ao ar")


def test_pedido_nasce_pendente_e_nao_executa(sala, pedido):
    assert pedido["estado"] == "pendente"
    with pytest.raises(AprovacaoRecusada, match="não está aprovado"):
        sala.aprovacoes.executar(pedido["numero"], lambda p: pytest.fail("não podia executar"))


def test_pedido_igual_nao_duplica(sala, pedido):
    outra_vez = sala.aprovacoes.pedir("teste", "SRE", "aplicar manifesto", "segunda-via", "conteúdo exato", "de novo")
    assert outra_vez["numero"] == pedido["numero"]
    assert len(sala.aprovacoes.listar()) == 1


def test_aprovar_executa_uma_vez_com_a_copia_guardada(sala, pedido):
    sala.aprovacoes.decidir(pedido["numero"], True, "Nara", pedido["selo"])
    vistos = []
    feito = sala.aprovacoes.executar(pedido["numero"], lambda p: vistos.append(p["conteudo"]) or "feito")
    assert (feito["estado"], feito["resultado"], feito["pessoa"]) == ("executado", "feito", "Nara")
    with pytest.raises(AprovacaoRecusada):
        sala.aprovacoes.executar(pedido["numero"], lambda p: vistos.append("de novo"))
    assert vistos == ["conteúdo exato"]


def test_duas_execucoes_ao_mesmo_tempo_rodam_uma(sala, pedido):
    sala.aprovacoes.decidir(pedido["numero"], True, "Nara", pedido["selo"])
    feitas = []

    def tentar(_):
        try:
            sala.aprovacoes.executar(pedido["numero"], lambda p: feitas.append(1) or "feito")
        except AprovacaoRecusada:
            pass

    with ThreadPoolExecutor(8) as linhas:
        list(linhas.map(tentar, range(8)))
    assert len(feitas) == 1


def test_negar_encerra_o_pedido(sala, pedido):
    assert sala.aprovacoes.decidir(pedido["numero"], False, "Nara", pedido["selo"])["estado"] == "negado"
    with pytest.raises(AprovacaoRecusada, match="já foi decidido"):
        sala.aprovacoes.decidir(pedido["numero"], True, "Nara", pedido["selo"])


def test_decisao_exige_nome_e_o_conteudo_que_estava_na_tela(sala, pedido):
    with pytest.raises(AprovacaoRecusada, match="nome"):
        sala.aprovacoes.decidir(pedido["numero"], True, "  ", pedido["selo"])
    with pytest.raises(AprovacaoRecusada, match="não é o que estava na tela"):
        sala.aprovacoes.decidir(pedido["numero"], True, "Nara", selar("outro conteúdo"))
    assert sala.aprovacoes.ver(pedido["numero"])["estado"] == "pendente"


@pytest.mark.parametrize("trocar_selo", [False, True])
def test_conteudo_trocado_depois_da_aprovacao_nao_executa(sala, pedido, trocar_selo):
    sala.aprovacoes.decidir(pedido["numero"], True, "Nara", pedido["selo"])
    banco = sqlite3.connect(sala.aprovacoes.caminho)
    banco.execute("UPDATE pedidos SET conteudo = 'outro'")
    if trocar_selo:
        banco.execute("UPDATE pedidos SET selo = ?", (selar("outro"),))
    banco.commit()
    banco.close()
    with pytest.raises(AprovacaoRecusada, match="mudou depois da aprovação"):
        sala.aprovacoes.executar(pedido["numero"], lambda p: pytest.fail("não podia executar"))
    assert sala.aprovacoes.ver(pedido["numero"])["estado"] == "recusado"


def test_falha_na_execucao_fica_registrada(sala, pedido):
    sala.aprovacoes.decidir(pedido["numero"], True, "Nara", pedido["selo"])
    with pytest.raises(RuntimeError):
        sala.aprovacoes.executar(pedido["numero"], lambda p: (_ for _ in ()).throw(RuntimeError("cluster fora do ar")))
    assert sala.aprovacoes.ver(pedido["numero"])["resultado"] == "cluster fora do ar"
    assert [linha["tipo"] for linha in sala.trilha.ler()] == ["pedido", "decisao", "execucao"]
