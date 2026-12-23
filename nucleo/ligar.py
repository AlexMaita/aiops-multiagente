"""Sobe um serviço de container e deixa o portal na situação inicial dentro dele. Um serviço por vez, por causa da memória."""

import subprocess
import time

from ferramentas.cluster import arquivos_do_balde
from nucleo.ambiente import COM_MANIFESTO, Ambiente
from nucleo.caminhos import INFRA
from nucleo.containers import COMPOSE, Containers

ESPERA_S = 420
KUBECTL = ["docker", "exec", "-i", "aiops-multiagente-k3s", "kubectl"]


class NaoSubiu(Exception):
    pass


def subir(servico: str) -> None:
    subprocess.run([*COMPOSE, "up", "-d", servico], check=True)
    PREPARAR[servico]()


def descer(servico: str) -> None:
    subprocess.run([*COMPOSE, "rm", "--stop", "--force", "--volumes", servico], check=True)


def kubectl(*argumentos: str, entrada: str | None = None) -> str:
    """Como administrador do cluster. Só a preparação usa; os agentes passam pelas contas leitor e aplicador."""
    feito = subprocess.run([*KUBECTL, *argumentos], input=entrada, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return feito.stdout if feito.returncode == 0 else ""


def esperar(condicao, o_que: str) -> None:
    fim = time.monotonic() + ESPERA_S
    while not condicao():
        if time.monotonic() > fim:
            raise NaoSubiu(f"{o_que} não ficou pronto em {ESPERA_S} segundos.")
        time.sleep(3)


def preparar_k3s() -> None:
    esperar(lambda: " Ready" in kubectl("get", "nodes"), "O k3s")
    kubectl("apply", "-f", "-", entrada=(INFRA / "kubernetes" / "00-espaco.yaml").read_text(encoding="utf-8"))
    for nome in COM_MANIFESTO:
        voltar(nome)


def voltar(nome: str) -> None:
    """Põe um serviço na situação inicial. Apaga antes, senão a réplica boa continuaria no lugar da quebrada."""
    kubectl("-n", "portal", "delete", "deployment", nome, "--ignore-not-found", "--wait")
    esperar(lambda: not pods(nome), f"A saída de {nome}")
    if nome not in COM_MANIFESTO:
        return
    kubectl("apply", "-f", "-", entrada=Ambiente().vigentes[nome])
    # A segunda via começa quebrada: esperar por ela é esperar o erro da imagem aparecer.
    esperar(lambda: "ImagePullBackOff" in pods(nome) if nome == "segunda-via" else no_ar(nome), nome)


def pods(nome: str) -> str:
    return kubectl("-n", "portal", "get", "pods", "-l", f"app={nome}", "--no-headers")


def no_ar(nome: str) -> bool:
    """A versão nova terminou de entrar, todas as réplicas estão prontas e nenhuma da anterior ainda está saindo."""
    if not kubectl("-n", "portal", "rollout", "status", f"deployment/{nome}", "--timeout=20s"):
        return False
    pedidas = int(kubectl("-n", "portal", "get", "deployment", nome, "-o", "jsonpath={.spec.replicas}") or 0)
    linhas = pods(nome).splitlines()
    return len(linhas) == pedidas and all(linha.split()[1] == "1/1" for linha in linhas)


def preparar_localstack() -> None:
    from nucleo import baldes

    esperar(lambda: baldes.ligado(baldes.cliente()), "O LocalStack")
    saida = Containers(ao_vivo=True).rodar("terraform aplicar", arquivos_do_balde())
    if saida.codigo != 0:
        raise NaoSubiu(f"O Terraform não criou o balde de registros: {saida.texto[-500:]}")


PREPARAR = {"k3s": preparar_k3s, "localstack": preparar_localstack}
