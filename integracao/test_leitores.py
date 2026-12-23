"""Checkov, Trivy e promtool, cada um no seu container. Precisa só do Docker ligado."""

import json
import shutil
import subprocess

import pytest

from ferramentas.leitura import DADOS
from nucleo.caminhos import INFRA
from nucleo.containers import Containers
from nucleo.trivy import ler_relatorio

ABERTO = 'resource "aws_s3_bucket" "fotos" {\n  bucket = "fotos"\n}\n'


@pytest.fixture(scope="module", autouse=True)
def docker():
    if not shutil.which("docker") or subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        pytest.skip("O Docker está desligado.")


def rodar(operacao, **arquivos):
    return Containers(ao_vivo=True).rodar(operacao, {nome.replace("__", "."): texto for nome, texto in arquivos.items()})


def test_checkov_acha_mais_falha_no_balde_aberto():
    def falhas(texto):
        return json.loads(rodar("checkov", main__tf=texto).texto)["summary"]["failed"]

    assert falhas(ABERTO) > falhas((INFRA / "terraform" / "main.tf").read_text(encoding="utf-8"))


def test_trivy_acha_o_backdoor_pelo_inventario():
    inventario = (DADOS / "trivy" / "inventario-ouvidoria.cdx.json").read_text(encoding="utf-8")
    saida = rodar("trivy", inventario__cdx__json=inventario)
    assert ler_relatorio(json.loads(saida.texto))[0]["id"] == "CVE-2024-3094"


def test_promtool_recusa_expressao_quebrada():
    regra = "groups:\n- name: portal\n  rules:\n  - alert: Teste\n    expr: {}\n"
    assert rodar("promtool", regras__yml=regra.format("up == 0")).codigo == 0
    assert rodar("promtool", regras__yml=regra.format("sum(up")).codigo != 0
