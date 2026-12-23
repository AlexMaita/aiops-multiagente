"""Cada saída gravada tem de sair de novo, igual, do modelo e dos containers gravados. Isso impede gravação editada à mão."""

import re

import pytest

from nucleo.caminhos import LABORATORIOS, RAIZ
from nucleo.containers import Containers
from nucleo.execucao import carregar, em_markdown, ler_gravada, pastas, rodar
from nucleo.gravar import ambientes_da_conversa
from nucleo.modelo import ModeloDaSala

NUMEROS = list(pastas())


@pytest.mark.parametrize("numero", NUMEROS)
def test_laboratorio_gravado_sai_igual_de_novo(numero, tmp_path):
    gravada = ler_gravada(numero)
    nova = rodar(numero, ModeloDaSala(), Containers(), tmp_path)
    for campo in ("resposta", "arquivos", "passos", "pedidos", "conferencia"):
        assert nova[campo] == gravada[campo], campo


@pytest.mark.parametrize("numero", NUMEROS)
def test_versao_para_ler_e_a_mesma_gravacao(numero):
    assert (pastas()[numero] / "saida.md").read_text(encoding="utf-8") == em_markdown(ler_gravada(numero))


@pytest.mark.parametrize("situacao", range(4))
def test_toda_mensagem_pronta_tem_resposta_em_qualquer_situacao(situacao, tmp_path):
    for n, mensagem in enumerate(carregar(6).PRONTAS):
        assert rodar(6, ModeloDaSala(), Containers(), tmp_path / str(n), ambientes_da_conversa()[situacao], mensagem=mensagem)["resposta"]


def test_os_acertos_do_readme_sao_os_das_gravacoes():
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    no_readme = {int(n): (int(certos), int(total)) for n, certos, total in re.findall(r"^\| (\d+)\. .*\| (\d+) de (\d+) \|$", texto, re.MULTILINE)}
    gravados = {n: (sum(i["passou"] for i in ler_gravada(n)["conferencia"]), len(ler_gravada(n)["conferencia"])) for n in NUMEROS}
    assert no_readme == gravados


def test_cada_laboratorio_tem_texto_equipe_e_saida():
    for pasta in LABORATORIOS.glob("[0-9]*"):
        assert {"LEIA.md", "equipe.py", "saida.json", "saida.md"} <= {arquivo.name for arquivo in pasta.iterdir()}, pasta.name
