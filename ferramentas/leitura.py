"""Ferramentas que só leem: política, log, relatório do Trivy, inventário, procedimento e esteira."""

import json

from ferramentas.cerca import como_dado
from nucleo import contas, politica, trivy
from nucleo.ambiente import NOMES
from nucleo.caminhos import DADOS

MOSTRAR_FALHAS = 8


def ler_json(nome: str) -> dict:
    return json.loads((DADOS / nome).read_text(encoding="utf-8"))


def conferir_servico(servico: str) -> str:
    nome = servico.strip().lower().replace(" ", "-")
    if nome not in NOMES:
        raise ValueError(f"Serviço desconhecido: {servico}. Serviços: {', '.join(NOMES)}.")
    return nome


def consultar_politica(sala, assunto: str) -> str:
    """Devolve a regra da casa sobre um assunto: nome, regiao, privacidade, imagens ou manifesto."""
    return politica.consultar(assunto)


def ler_log(sala, servico: str) -> str:
    """Devolve as últimas linhas do log de um serviço."""
    caminho = DADOS / "logs" / f"{conferir_servico(servico)}.log"
    if not caminho.exists():
        raise ValueError(f"{servico} não tem log guardado.")
    return como_dado(f"log de {servico}", caminho.read_text(encoding="utf-8").strip())


def ler_relatorio_trivy(sala) -> str:
    """Devolve as falhas que o Trivy achou na imagem da ouvidoria, já em ordem de prioridade."""
    falhas = trivy.ler_relatorio(ler_json("trivy/relatorio-ouvidoria.json"))
    total = ", ".join(f"{quantas} {gravidade}" for gravidade, quantas in trivy.contar(falhas).items())
    linhas = [
        f"{f['id']} | {f['gravidade']} | {', '.join(f['pacotes'])} {f['instalada']} | corrigido em {f['corrigida'] or 'sem correção'} | {f['titulo'][:110]}"
        for f in falhas[:MOSTRAR_FALHAS]
    ]
    return como_dado("relatório do Trivy", f"Total: {total}. As {len(linhas)} primeiras:\n" + "\n".join(linhas))


def ler_inventario(sala) -> str:
    """Devolve o gasto da nuvem, os recursos parados ou grandes demais e a economia já calculada."""
    inventario = ler_json("inventario.json")
    conta = contas.economia(inventario)
    itens = "\n".join(f"- {i['id']}: {i['motivo']}. Ação: {i['acao']}. Economia: {contas.reais(i['por_mes'])} por mês." for i in conta["itens"])
    return (
        f"Gasto do mês passado: {contas.reais(inventario['gasto_mes_anterior'])}. "
        f"Deste mês: {contas.reais(inventario['gasto_mes_atual'])}, aumento de {conta['aumento_porcento']}%.\n{itens}\n"
        f"Economia total: {contas.reais(conta['por_mes'])} por mês, {contas.reais(conta['por_ano'])} por ano.\n"
        f"Custo de fazer a mudança: {contas.reais(conta['custo_da_mudanca'])}. Retorno no primeiro ano: {conta['retorno_porcento']}%."
    )


def ler_procedimento(sala, servico: str, sinal: str) -> str:
    """Acha o procedimento escrito de um serviço pelas palavras do sinal observado, como 'conexões esgotadas'."""
    nome = conferir_servico(servico)
    palavras = {palavra for palavra in sinal.lower().split() if len(palavra) > 3}
    candidatos = []
    for caminho in sorted((DADOS / "procedimentos").glob("*.md")):
        texto = caminho.read_text(encoding="utf-8")
        if f"Serviço: {nome}\n" in texto:
            candidatos.append((sum(palavra in texto.lower() for palavra in palavras), caminho.name, texto))
    if not candidatos or max(candidatos)[0] == 0:
        raise ValueError(f"Não há procedimento de {nome} para '{sinal}'.")
    _, arquivo, texto = max(candidatos)
    return como_dado(arquivo, texto.strip())


def ler_esteira(sala) -> str:
    """Devolve o arquivo da esteira de testes do portal, no formato do GitHub Actions."""
    return como_dado("esteira", (DADOS / "esteira" / "lenta.yml").read_text(encoding="utf-8").strip())


FERRAMENTAS = [consultar_politica, ler_log, ler_relatorio_trivy, ler_inventario, ler_procedimento, ler_esteira]
