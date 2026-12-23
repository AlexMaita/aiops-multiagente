import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from nucleo.trilha import Trilha, primeira_linha_quebrada


@pytest.fixture
def trilha(tmp_path):
    trilha = Trilha(tmp_path / "auditoria.jsonl")
    for n in range(4):
        trilha.anotar("lab", "SRE", "ferramenta", f"passo {n}")
    return trilha


def test_trilha_inteira_confere(trilha):
    assert primeira_linha_quebrada(trilha.ler()) is None


@pytest.mark.parametrize("estragar, quebrada", [
    (lambda linhas: linhas[1].update(resumo="outra coisa"), 2),
    (lambda linhas: linhas.pop(1), 3),
    (lambda linhas: linhas.insert(0, linhas.pop(2)), 3),
    (lambda linhas: linhas[0].update(quem="outra pessoa"), 1),
])
def test_linha_editada_retirada_ou_trocada_aparece(trilha, estragar, quebrada):
    linhas = trilha.ler()
    estragar(linhas)
    assert primeira_linha_quebrada(linhas) == quebrada


def test_ferramentas_em_paralelo_nao_quebram_a_corrente(tmp_path):
    trilha = Trilha(tmp_path / "auditoria.jsonl")
    with ThreadPoolExecutor(8) as linhas:
        list(linhas.map(lambda n: trilha.anotar("lab", "SRE", "ferramenta", str(n)), range(40)))
    assert len(trilha.ler()) == 40
    assert primeira_linha_quebrada(trilha.ler()) is None


def test_cada_linha_e_um_json(trilha):
    assert all(json.loads(texto)["execucao"] == "lab" for texto in trilha.caminho.read_text(encoding="utf-8").splitlines())
