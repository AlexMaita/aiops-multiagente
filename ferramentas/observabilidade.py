"""Métricas, rastros, canário, previsão, alerta e painel. Os números vêm de dados simulados; as contas são de verdade."""

import json

import yaml

from ferramentas.leitura import conferir_servico, ler_json
from nucleo import contas
from nucleo.ambiente import COM_MANIFESTO, SERVICOS
from nucleo.caminhos import gravar_saida


def medidas(sala, servico: str) -> dict:
    """As medidas simuladas seguem o que está no ar: serviço com réplica pronta usa os números de depois da correção."""
    dados = ler_json("metricas.json")
    if servico in dados["depois_da_correcao"] and pronto(sala, servico):
        return dados["depois_da_correcao"][servico]
    return dados["servicos"][servico]


def pronto(sala, servico: str) -> bool:
    from ferramentas.cluster import linhas_do_pod

    return servico not in COM_MANIFESTO or any(linha.split()[1].split("/")[0] != "0" for linha in linhas_do_pod(sala, servico))


def ver_metricas(sala, servico: str) -> str:
    """Devolve pedidos por minuto, porcentagem de erro, tempo de resposta e conexões de um serviço."""
    nome = conferir_servico(servico)
    m = medidas(sala, nome)
    return (
        f"{nome}: {m['pedidos_por_minuto']} pedidos por minuto, {m['erro_porcento']}% de erro, "
        f"95% das respostas em até {m['p95_ms']} ms, {m['conexoes_banco']} conexões no banco."
    )


def ver_rastros(sala, servico: str) -> str:
    """Devolve o caminho de alguns pedidos recentes de um serviço, com o erro de cada um."""
    rastros = ler_json("rastros.json").get(conferir_servico(servico))
    if not rastros:
        raise ValueError(f"Não há rastros de {servico}.")
    return "\n".join(f"{r['rastro']}: {' > '.join(r['caminho'])}. Status {r['status']}. Erro: {r['erro'] or 'nenhum'}." for r in rastros)


def estado_dos_servicos(sala) -> str:
    """Devolve a situação de todos os serviços do portal agora."""
    linhas = []
    for servico in SERVICOS:
        m = medidas(sala, servico["nome"])
        situacao = "no ar" if pronto(sala, servico["nome"]) else "FORA DO AR, nenhuma réplica pronta"
        linhas.append(f"{servico['titulo']}: {situacao}, {m['erro_porcento']}% de erro.")
    return "\n".join(linhas)


def medir_canario(sala, servico: str) -> str:
    """Compara a versão canário com a estável e devolve a decisão da regra de 5% de erro."""
    medida = ler_json("metricas.json")["canario"].get(conferir_servico(servico))
    if not medida:
        raise ValueError(f"{servico} não tem canário no ar.")
    decisao = contas.decidir_canario(medida["canario"]["erros"], medida["canario"]["pedidos"])
    estavel = medida["estavel"]["erros"] / medida["estavel"]["pedidos"] * 100
    return (
        f"Canário: {medida['canario']['erros']} erros em {medida['canario']['pedidos']} pedidos ({decisao['erro_porcento']}%). "
        f"Estável: {estavel:.1f}%. Decisão da regra: {decisao['decisao']}, {decisao['porque']}."
    )


def listar_metricas(sala) -> str:
    """Devolve as métricas que existem no Prometheus do portal e os rótulos de cada uma."""
    return "\n".join(f"{nome}: {descricao}" for nome, descricao in ler_json("metricas.json")["catalogo"].items())


def prever_disco_cheio(sala) -> str:
    """Calcula em quantos dias o disco do banco chega a 90% e a 100%, pela tendência dos últimos 14 dias."""
    disco = ler_json("metricas.json")["disco_do_banco_gb"]
    p = contas.prever_disco(disco["por_dia"], disco["tamanho"])
    return (
        f"Uso atual: {p['uso_porcento']}% de {disco['tamanho']} GB. Crescimento: {p['gb_por_dia']} GB por dia. "
        f"Chega a 90% em {p['dias_ate_90']} dias e enche em {p['dias_ate_cheio']} dias."
    )


def gravar_alerta(sala, nome: str, expressao_promql: str, minutos: int) -> str:
    """Grava uma regra de alerta em regras.yml e confere a sintaxe com o promtool. O nome não leva espaço."""
    if not nome.isidentifier() or not nome.isascii():
        raise ValueError("O nome do alerta aceita só letras sem acento, números e sublinhado.")
    regra = {"alert": nome, "expr": expressao_promql, "for": f"{int(minutos)}m", "labels": {"gravidade": "alta"}}
    texto = yaml.safe_dump({"groups": [{"name": "portal", "rules": [regra]}]}, allow_unicode=True, sort_keys=False)
    gravar_saida(sala.pasta, "regras.yml", texto)
    saida = sala.containers.rodar("promtool", {"regras.yml": texto})
    return f"{'Regra aceita' if saida.codigo == 0 else 'Regra recusada'} pelo promtool. {saida.texto}"


def gravar_painel_grafana(sala, titulo: str, expressoes: list[str]) -> str:
    """Grava painel.json, um painel do Grafana com um gráfico para cada expressão PromQL."""
    if not expressoes:
        raise ValueError("Passe ao menos uma expressão PromQL.")
    paineis = [
        {
            "id": n, "type": "timeseries", "title": expressao[:60],
            "gridPos": {"h": 8, "w": 12, "x": 12 * ((n - 1) % 2), "y": 8 * ((n - 1) // 2)},
            "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
            "targets": [{"refId": "A", "expr": expressao}],
        }
        for n, expressao in enumerate(expressoes, start=1)
    ]
    painel = {"title": titulo, "schemaVersion": 41, "refresh": "30s", "time": {"from": "now-6h", "to": "now"}, "panels": paineis}
    gravar_saida(sala.pasta, "painel.json", json.dumps(painel, ensure_ascii=False, indent=2) + "\n")
    return f"painel.json gravado com {len(paineis)} gráficos."


FERRAMENTAS = [
    ver_metricas, ver_rastros, estado_dos_servicos, medir_canario, listar_metricas, prever_disco_cheio, gravar_alerta, gravar_painel_grafana,
]
