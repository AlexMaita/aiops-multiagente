"""Com o LocalStack ligado: python abrir.py subir localstack, depois python abrir.py testes integracao/test_localstack.py"""

import pytest

from ferramentas.cluster import arquivos_do_balde
from ferramentas.infra import resumir_plano
from nucleo import baldes
from nucleo.ambiente import BALDE
from nucleo.containers import Containers

NOVO = "rio-manso-integracao-prova"


@pytest.fixture(scope="module")
def s3():
    cliente = baldes.cliente()
    if not baldes.ligado(cliente):
        pytest.skip("O LocalStack está desligado.")
    return cliente


def test_balde_criado_pelo_painel_nasce_fechado(s3):
    criado = baldes.criar(s3, NOVO)
    try:
        assert criado == {"nome": NOVO, "versionado": True, "criptografado": True, "privado": True, "objetos": 0}
        assert NOVO in [balde["nome"] for balde in baldes.listar(s3)]
    finally:
        s3.delete_bucket(Bucket=NOVO)


def test_nome_fora_do_padrao_nao_chega_ao_localstack(s3):
    with pytest.raises(baldes.BaldeRecusado):
        baldes.criar(s3, "fotos")


def test_terraform_recusa_argumento_que_nao_existe(s3):
    arquivos = arquivos_do_balde()
    arquivos["main.tf"] = arquivos["main.tf"].replace(f'bucket = "{BALDE}"', f'bucket = "{BALDE}"\n  publico = false')
    saida = Containers(ao_vivo=True).rodar("terraform planejar", arquivos)
    assert saida.codigo != 0
    assert "Unsupported argument" in resumir_plano(saida.codigo, saida.texto)
