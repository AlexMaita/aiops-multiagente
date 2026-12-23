import json

import pytest

from nucleo.caminhos import DADOS
from nucleo.contas import decidir_canario, economia, prever_disco, reais

INVENTARIO = json.loads((DADOS / "inventario.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("erros, pedidos, decisao", [
    (0, 100, "promover"), (5, 100, "promover"), (6, 100, "reverter"), (51, 1000, "reverter"), (50, 1000, "promover"),
    (10, 49, "esperar"), (0, 0, "esperar"), (3, 50, "reverter"),
])
def test_canario_reverte_so_acima_de_5_porcento(erros, pedidos, decisao):
    assert decidir_canario(erros, pedidos)["decisao"] == decisao


def test_economia_soma_so_o_que_esta_parado_ou_ocioso():
    conta = economia(INVENTARIO)
    assert {item["id"]: item["por_mes"] for item in conta["itens"]} == {"vol-anexos-antigos": 240.0, "ip-homologacao": 21.5, "bd-portal": 2220.0}
    assert (conta["por_mes"], conta["por_ano"], conta["aumento_porcento"]) == (2481.5, 29778.0, 40.0)
    assert (conta["custo_da_mudanca"], conta["retorno_porcento"]) == (2240.0, 1229)


def test_instancia_com_memoria_ocupada_nao_diminui():
    inventario = json.loads(json.dumps(INVENTARIO))
    next(r for r in inventario["recursos"] if r["id"] == "bd-portal")["memoria_media"] = 80
    assert "bd-portal" not in [item["id"] for item in economia(inventario)["itens"]]


def test_previsao_de_disco():
    assert prever_disco([10, 20, 30, 40], 100) == {"gb_por_dia": 10.0, "uso_porcento": 40.0, "dias_ate_90": 5, "dias_ate_cheio": 6}
    assert prever_disco([50, 50, 50], 100)["dias_ate_cheio"] is None
    assert prever_disco([70, 80, 95], 100)["dias_ate_90"] == 0


def test_reais_no_formato_brasileiro():
    assert reais(29778) == "R$ 29.778,00"
