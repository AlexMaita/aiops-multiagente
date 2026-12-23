"""A única porta para fora do projeto: uma lista fechada de operações, cada uma com o comando fixo.

O agente nunca escreve um comando. Ele entrega um arquivo, e o arquivo entra no container por uma pasta própria.
Sem FERRAMENTAS_AO_VIVO=1, a mesma operação devolve a saída gravada de uma execução real.
"""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from nucleo import configuracao
from nucleo.caminhos import ESTADO, GRAVACOES, INFRA
from nucleo.gravacoes import Gravacoes, SemGravacao, chave_de

TEMPO_LIMITE_S = 900
COMPOSE = ["docker", "compose", "-f", str(INFRA / "compose.yaml")]
INICIAR_TERRAFORM = "terraform init -input=false -no-color > inicio.txt 2>&1 || { cat inicio.txt; exit 3; }; "


@dataclass
class Saida:
    codigo: int
    texto: str
    gravado_em: str | None = None


@dataclass
class Operacao:
    """`comando` recebe a pasta com os arquivos de entrada. `pela_entrada` manda o arquivo por stdin em vez de pasta."""

    comando: object
    pela_entrada: bool = False
    pasta_fixa: str | None = None


def _ferramenta(servico: str, *argumentos: str, entrada: list[str] | None = None):
    def montar(pasta: Path) -> list[str]:
        nome = ["--name", f"aiops-multiagente-{servico}"]
        return [*COMPOSE, "run", "--rm", "-T", *nome, "-v", f"{pasta}:/trabalho", *(entrada or []), servico, *argumentos]
    return montar


def _terraform(comando: str):
    return _ferramenta("terraform", "-c", INICIAR_TERRAFORM + comando, entrada=["--entrypoint", "sh"])


def _kubectl(papel: str, *argumentos: str):
    conta = f"--as=system:serviceaccount:portal:{papel}"
    return lambda pasta: ["docker", "exec", "-i", "aiops-multiagente-k3s", "kubectl", conta, "-n", "portal", *argumentos]


OPERACOES = {
    "checkov": Operacao(_ferramenta("checkov", "-f", "/trabalho/main.tf", "--framework", "terraform", "-o", "json", "--compact", "--soft-fail")),
    "promtool": Operacao(_ferramenta("promtool", "check", "rules", "/trabalho/regras.yml")),
    "trivy": Operacao(_ferramenta("trivy", "sbom", "--quiet", "--format", "json", "/trabalho/inventario.cdx.json")),
    "terraform planejar": Operacao(_terraform("terraform validate -no-color && terraform plan -input=false -no-color")),
    "terraform aplicar": Operacao(_terraform("terraform apply -auto-approve -input=false -no-color"), pasta_fixa="registros"),
    "terraform planejar remoção": Operacao(_terraform("terraform plan -destroy -input=false -no-color"), pasta_fixa="registros"),
    "terraform remover": Operacao(_terraform("terraform destroy -auto-approve -input=false -no-color"), pasta_fixa="registros"),
    "kubernetes ensaiar": Operacao(_kubectl("aplicador", "apply", "--dry-run=server", "-f", "-"), pela_entrada=True),
    "kubernetes aplicar": Operacao(_kubectl("aplicador", "apply", "-f", "-"), pela_entrada=True),
    "kubernetes pods": Operacao(_kubectl("leitor", "get", "pods")),
    "kubernetes eventos": Operacao(_kubectl("leitor", "get", "events", "--sort-by=.lastTimestamp")),
}


class Containers:
    def __init__(self, gravacoes: Gravacoes | None = None, ao_vivo: bool | None = None, gravar: bool = False):
        self.gravacoes = gravacoes or Gravacoes(GRAVACOES / "containers.json")
        self.ao_vivo = configuracao.FERRAMENTAS_AO_VIVO if ao_vivo is None else ao_vivo
        self.gravar = gravar
        self.faltando: list[tuple[str, dict, str]] = []

    def tem(self, operacao: str, arquivos: dict[str, str] | None = None, momento: str = "") -> bool:
        return self.gravacoes.buscar(chave_de([operacao, arquivos or {}, momento])) is not None

    def rodar(self, operacao: str, arquivos: dict[str, str] | None = None, momento: str = "") -> Saida:
        """`momento` diz em que situação o ambiente está, para a mesma leitura poder ter um antes e um depois."""
        arquivos = arquivos or {}
        chave = chave_de([operacao, arquivos, momento])
        if not self.ao_vivo:
            gravada = self.gravacoes.buscar(chave)
            if gravada is None:
                self.faltando.append((operacao, arquivos, momento))
                raise SemGravacao(f"Não há saída gravada de '{operacao}' para este conteúdo. Para executar de verdade, ligue o Docker e FERRAMENTAS_AO_VIVO=1.")
            return Saida(gravada["codigo"], gravada["texto"], gravada["gravado_em"])
        saida = executar(OPERACOES[operacao], arquivos, chave)
        if self.gravar:
            self.gravacoes.guardar(chave, {"operacao": operacao, "momento": momento, "codigo": saida.codigo, "texto": saida.texto})
        return saida


def executar(operacao: Operacao, arquivos: dict[str, str], chave: str) -> Saida:
    pasta = ESTADO / "oficina" / (operacao.pasta_fixa or chave)
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, conteudo in arquivos.items():
        (pasta / nome).write_text(conteudo, encoding="utf-8", newline="\n")
    entrada = "\n---\n".join(arquivos.values()) if operacao.pela_entrada else None
    try:
        processo = subprocess.run(
            operacao.comando(pasta), input=entrada, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TEMPO_LIMITE_S
        )
    except FileNotFoundError:
        return Saida(127, "O comando docker não foi encontrado. Instale o Docker ou apague FERRAMENTAS_AO_VIVO do .env.")
    except subprocess.TimeoutExpired:
        return Saida(124, f"A ferramenta passou de {TEMPO_LIMITE_S} segundos e foi abandonada.")
    # O compose avisa no stderr até quando dá certo, então ele só entra quando a ferramenta falhou.
    texto = processo.stdout if processo.returncode == 0 else f"{processo.stdout}\n{processo.stderr}"
    return Saida(processo.returncode, texto.strip())
