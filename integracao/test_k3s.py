"""Com o k3s ligado: python abrir.py subir k3s, depois python abrir.py testes integracao/test_k3s.py"""

import ssl
import urllib.error
import urllib.request

import pytest

from nucleo.ambiente import Ambiente
from nucleo.containers import Containers
from nucleo.ligar import kubectl

VIGENTES = Ambiente().vigentes


@pytest.fixture(scope="module", autouse=True)
def cluster():
    if " Ready" not in kubectl("get", "nodes"):
        pytest.skip("O k3s está desligado.")


def pode(papel: str, *acao: str) -> bool:
    return kubectl("auth", "can-i", *acao, "-n", "portal", f"--as=system:serviceaccount:portal:{papel}").strip() == "yes"


def test_api_recusa_quem_nao_se_identifica():
    with pytest.raises(urllib.error.HTTPError) as erro:
        # O certificado é do próprio cluster. Aqui só interessa a recusa.
        urllib.request.urlopen("https://127.0.0.1:4287/api/v1/namespaces/portal/pods", timeout=60, context=ssl._create_unverified_context())
    assert erro.value.code == 401


def test_conta_que_le_nao_muda_e_a_que_aplica_nao_apaga():
    assert pode("leitor", "list", "pods")
    assert not any(pode("leitor", verbo, "deployments") for verbo in ("create", "patch", "update", "delete"))
    assert pode("aplicador", "patch", "deployments")
    assert not any(pode("aplicador", *acao) for acao in (("delete", "deployments"), ("get", "secrets"), ("create", "pods"), ("create", "rolebindings")))


def test_ensaio_no_servidor_nao_muda_nada():
    antes = kubectl("-n", "portal", "get", "deployment", "ouvidoria", "-o", "jsonpath={.spec.replicas}")
    saida = Containers(ao_vivo=True).rodar("kubernetes ensaiar", {"manifesto.yaml": VIGENTES["ouvidoria"].replace("replicas: 1", "replicas: 2")})
    assert saida.codigo == 0 and "server dry run" in saida.texto
    assert kubectl("-n", "portal", "get", "deployment", "ouvidoria", "-o", "jsonpath={.spec.replicas}") == antes


def test_servidor_recusa_manifesto_de_outro_espaco():
    saida = Containers(ao_vivo=True).rodar("kubernetes ensaiar", {"manifesto.yaml": VIGENTES["ouvidoria"].replace("namespace: portal", "namespace: kube-system")})
    assert saida.codigo != 0
