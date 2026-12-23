"""O que se faz pelo terminal: escolher um laboratório, rodar e ligar ou desligar um container."""

import sys

from nucleo import configuracao
from nucleo.containers import Containers
from nucleo.execucao import ler_gravada, pastas, rodar
from nucleo.gravacoes import SemGravacao

ABRIR_O_PAINEL = 10


def menu() -> int:
    while True:
        print("\nSala de controle de Rio Manso\n")
        for numero, pasta in pastas().items():
            gravada = ler_gravada(numero)
            print(f"  {numero:>2}  {gravada['titulo'] if gravada else pasta.name[3:]}")
        print("   p  abrir o painel\n   s  sair\n")
        try:
            escolha = input("Número do laboratório: ").strip().lower()
        except EOFError:
            return 0
        if escolha == "s":
            return 0
        if escolha == "p":
            return ABRIR_O_PAINEL
        laboratorio(escolha)


def laboratorio(texto: str) -> int:
    if not texto.isdigit() or int(texto) not in pastas():
        print(f"Não existe laboratório {texto}. Os números vão de 1 a {len(pastas())}.")
        return 1
    from nucleo.modelo import ErroDoModelo, ModeloDaSala

    print("Rodando a equipe" + ("." if configuracao.LLM_BASE_URL else " com as respostas gravadas do modelo."), flush=True)
    try:
        execucao = rodar(int(texto), ModeloDaSala(), Containers())
    except (SemGravacao, ErroDoModelo) as erro:
        print(erro)
        return 1
    print(resumo(execucao))
    return 0


def resumo(e: dict) -> str:
    passos = [f"  {n}. {p['quem']}: {p['resumo']}" for n, p in enumerate(e["passos"], start=1)]
    conferencia = [f"  [{'certo' if item['passou'] else 'errado'}] {item['item']}" for item in e["conferencia"]]
    pedidos = [f"  {p['numero']}. {p['acao']} em {p['alvo']}, pedido por {p['quem']}" for p in e["pedidos"]] or ["  nenhum"]
    return "\n".join([f"\n{e['titulo']}", "\nPassos", *passos, "\nResposta", e["resposta"], "\nConferência por código", *conferencia, "\nEspera aprovação", *pedidos])


def principal(argumentos: list[str]) -> int:
    match argumentos:
        case ["menu"]:
            return menu()
        case ["lab", numero]:
            return laboratorio(numero)
        case ["subir" | "descer" as acao, "localstack" | "k3s" as servico]:
            from nucleo import ligar

            try:
                (ligar.subir if acao == "subir" else ligar.descer)(servico)
            except ligar.NaoSubiu as erro:
                print(erro)
                return 1
            print(f"{servico} {'ligado e preparado' if acao == 'subir' else 'desligado'}.")
            return 0
        case _:
            print("Uso: menu | lab <número> | subir <localstack ou k3s> | descer <localstack ou k3s>")
            return 1


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
