"""Grava execuções reais em revezamento, para o modelo e os containers nunca ocuparem a memória juntos.

`modelo` roda os laboratórios até faltar a saída de uma ferramenta e anota o que faltou.
`containers`, `localstack` e `k3s` rodam só o que faltou. Repetindo, cada laboratório chega ao fim com respostas e saídas de verdade.
"""

import datetime
import json
import sys
import tempfile
from pathlib import Path

from ferramentas.cluster import APLICAR, arquivos_do_balde
from nucleo import baldes, ligar
from nucleo.ambiente import COM_MANIFESTO, Ambiente
from nucleo.caminhos import ESTADO
from nucleo.containers import Containers
from nucleo.execucao import carregar, em_markdown, ler_gravada, pastas, rodar
from nucleo.gravacoes import SemGravacao
from nucleo.modelo import LoteCompleto, ModeloDaSala

FALTANDO = ESTADO / "faltando.json"
CHAMADAS_POR_LOTE = 15


def gravar_modelo(numeros: list[int]) -> int:
    """Devolve 0 quando acabou, 2 quando o lote encheu e 3 quando falta saída de container."""
    containers = Containers(ao_vivo=False)
    novas = 0
    for numero, opcoes, ambiente in _execucoes(numeros):
        modelo = ModeloDaSala(gravar=True, limite_de_chamadas=CHAMADAS_POR_LOTE - novas)
        with tempfile.TemporaryDirectory() as estado:
            try:
                execucao = rodar(numero, modelo, containers, Path(estado), ambiente, **opcoes)
            except LoteCompleto:
                print("Lote completo. Descarregue o modelo e rode de novo.")
                return 2
            except SemGravacao as erro:
                print(f"{numero:02}: parou. {erro}")
                novas += modelo.chamadas_novas
                continue
        novas += modelo.chamadas_novas
        if opcoes:
            print(f"{numero:02}: {opcoes}")
            continue
        print(f"{numero:02}: {sum(item['passou'] for item in execucao['conferencia'])} de {len(execucao['conferencia'])}")
        guardar(execucao)
    FALTANDO.parent.mkdir(exist_ok=True)
    FALTANDO.write_text(json.dumps(containers.faltando, ensure_ascii=False, indent=1), encoding="utf-8")
    return 3 if containers.faltando else 0


def _execucoes(numeros: list[int]):
    for numero in numeros:
        yield numero, {}, None
        if numero == 6:
            # A conversa do painel usa o ambiente de verdade, então cada mensagem é gravada antes e depois das mudanças.
            for mensagem in carregar(6).PRONTAS:
                for ambiente in ambientes_da_conversa():
                    yield numero, {"mensagem": mensagem}, ambiente


def ambientes_da_conversa() -> list[Ambiente]:
    """Segunda via parada ou de volta, com e sem o balde."""
    todos = []
    for corrigido in (False, True):
        for balde in (True, False):
            ambiente = Ambiente()
            if corrigido:
                ambiente.vigentes["segunda-via"] = ambiente.vigentes["segunda-via"].replace("1.72-alpine", "1.27-alpine")
            ambiente.balde_existe = balde
            todos.append(ambiente)
    return todos


def guardar(execucao: dict) -> None:
    execucao = {"gravado_em": str(datetime.date.today()), **execucao}
    pasta = pastas()[execucao["numero"]]
    (pasta / "saida.json").write_text(json.dumps(execucao, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (pasta / "saida.md").write_text(em_markdown(execucao), encoding="utf-8", newline="\n")


def faltando(comeco: str) -> list:
    itens = json.loads(FALTANDO.read_text(encoding="utf-8")) if FALTANDO.exists() else []
    return [item for item in itens if item[0].startswith(comeco)]


def gravar_containers(containers: Containers, comeco: str) -> None:
    """Roda só as operações que faltam e cujo nome começa por `comeco`, como 'terraform planejar' ou 'checkov'."""
    for operacao, arquivos, momento in faltando(comeco):
        _gravar(containers, operacao, arquivos, momento)


def gravar_localstack(containers: Containers) -> None:
    """Com o LocalStack ligado: a lista de baldes, os planos que faltam, o plano de remoção, a remoção e a lista depois dela."""
    gravar_containers(containers, "terraform planejar")
    if containers.tem("terraform remover", arquivos_do_balde()):
        return
    s3 = baldes.cliente()
    baldes.gravar(True, baldes.listar(s3))
    for operacao in ("terraform planejar remoção", "terraform remover"):
        _gravar(containers, operacao, arquivos_do_balde())
    baldes.gravar(False, baldes.listar(s3))


def gravar_k3s(containers: Containers) -> None:
    """Com o k3s ligado: a situação inicial e, para cada manifesto pedido, o ensaio, a aplicação e a situação depois dela."""
    for nome in COM_MANIFESTO:
        _ler_cluster(containers, Ambiente().momento(nome))
    gravar_containers(containers, "kubernetes ensaiar")
    for alvo, manifesto in _manifestos_para_aplicar():
        ambiente = Ambiente()
        ambiente.vigentes[alvo] = manifesto
        if containers.tem("kubernetes pods", momento=ambiente.momento(alvo)):
            continue
        for operacao in ("kubernetes ensaiar", "kubernetes aplicar"):
            _gravar(containers, operacao, {"manifesto.yaml": manifesto})
        ligar.esperar(lambda: ligar.no_ar(alvo), alvo)
        _ler_cluster(containers, ambiente.momento(alvo))
        ligar.voltar(alvo)


def _ler_cluster(containers: Containers, momento: str) -> None:
    for operacao in ("kubernetes pods", "kubernetes eventos"):
        _gravar(containers, operacao, momento=momento)


def _gravar(containers: Containers, operacao: str, arquivos: dict[str, str] | None = None, momento: str = "") -> None:
    """O que já está gravado fica: o modelo respondeu àquele texto, e outro nome de réplica invalidaria a resposta."""
    if not containers.tem(operacao, arquivos, momento):
        saida = containers.rodar(operacao, arquivos, momento)
        print(f"{operacao} {momento}: código {saida.codigo}, {len(saida.texto)} letras", flush=True)


def _manifestos_para_aplicar() -> list[tuple[str, str]]:
    """O que uma pessoa pode aprovar no painel: os pedidos das execuções gravadas e a correção usada pela conversa."""
    pedidos = [p for numero in pastas() for p in (ler_gravada(numero) or {"pedidos": []})["pedidos"] if p["acao"] == APLICAR]
    corrigido = ("segunda-via", ambientes_da_conversa()[-1].vigentes["segunda-via"])
    return list(dict.fromkeys([corrigido, *((p["alvo"], p["conteudo"]) for p in pedidos)]))


def principal(argumentos: list[str]) -> int:
    ao_vivo = Containers(ao_vivo=True, gravar=True)
    match argumentos:
        case ["modelo", *numeros]:
            return gravar_modelo([int(n) for n in numeros] or list(pastas()))
        case ["containers", comeco]:
            gravar_containers(ao_vivo, comeco)
        case ["localstack"]:
            gravar_localstack(ao_vivo)
        case ["k3s"]:
            gravar_k3s(ao_vivo)
        case _:
            print("Uso: gravar modelo [números] | gravar containers <operação> | gravar localstack | gravar k3s")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
