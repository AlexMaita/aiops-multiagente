"""Contas que o modelo não faz: economia, retorno, previsão de disco e decisão do canário."""

CPU_OCIOSA = 20
MEMORIA_OCIOSA = 40
LIMITE_DE_ERRO_DO_CANARIO = 5.0
MINIMO_DE_PEDIDOS = 50
ALERTA_DE_DISCO = 0.90


def economia(inventario: dict) -> dict:
    """Volume solto e IP sem uso saem inteiros. Instância ociosa economiza a diferença para o tamanho menor."""
    itens = []
    for recurso in inventario["recursos"]:
        if recurso["tipo"] in ("volume", "ip") and recurso["ligado_a"] is None:
            motivo = "volume solto" if recurso["tipo"] == "volume" else "IP sem uso"
            itens.append({"id": recurso["id"], "motivo": motivo, "acao": "remover", "por_mes": recurso["custo"]})
        elif recurso["tipo"] == "instancia" and recurso["cpu_media"] < CPU_OCIOSA and recurso["memoria_media"] < MEMORIA_OCIOSA:
            itens.append({
                "id": recurso["id"],
                "motivo": f"CPU média de {recurso['cpu_media']}% e memória de {recurso['memoria_media']}%",
                "acao": f"trocar {recurso['tamanho']} por {recurso['menor']['tamanho']}",
                "por_mes": round(recurso["custo"] - recurso["menor"]["custo"], 2),
            })
    por_mes = round(sum(item["por_mes"] for item in itens), 2)
    antes, agora = inventario["gasto_mes_anterior"], inventario["gasto_mes_atual"]
    custo = inventario["mudanca"]["horas"] * inventario["mudanca"]["valor_da_hora"]
    return {
        "aumento_porcento": round((agora - antes) / antes * 100, 1),
        "itens": itens,
        "por_mes": por_mes,
        "por_ano": round(por_mes * 12, 2),
        "custo_da_mudanca": round(custo, 2),
        "retorno_porcento": round((por_mes * 12 - custo) / custo * 100),
    }


def decidir_canario(erros: int, pedidos: int) -> dict:
    """Acima de 5% de erro reverte. Com poucos pedidos a taxa não diz nada, e a resposta é esperar."""
    if pedidos < MINIMO_DE_PEDIDOS:
        return {"decisao": "esperar", "erro_porcento": None, "porque": f"menos de {MINIMO_DE_PEDIDOS} pedidos"}
    taxa = erros / pedidos * 100
    if taxa > LIMITE_DE_ERRO_DO_CANARIO:
        return {"decisao": "reverter", "erro_porcento": round(taxa, 1), "porque": f"acima de {LIMITE_DE_ERRO_DO_CANARIO:.0f}% de erro"}
    return {"decisao": "promover", "erro_porcento": round(taxa, 1), "porque": f"até {LIMITE_DE_ERRO_DO_CANARIO:.0f}% de erro"}


def prever_disco(por_dia: list[float], tamanho: float) -> dict:
    """Reta de mínimos quadrados sobre os últimos dias, a mesma ideia do predict_linear do Prometheus."""
    n = len(por_dia)
    meio_x, meio_y = (n - 1) / 2, sum(por_dia) / n
    inclinacao = sum((x - meio_x) * (y - meio_y) for x, y in enumerate(por_dia)) / sum((x - meio_x) ** 2 for x in range(n))
    hoje = meio_y + inclinacao * (n - 1 - meio_x)

    def dias_ate(alvo: float) -> int | None:
        if por_dia[-1] >= alvo:
            return 0
        return int((alvo - hoje) / inclinacao) if inclinacao > 0 else None

    return {
        "gb_por_dia": round(inclinacao, 2),
        "uso_porcento": round(por_dia[-1] / tamanho * 100, 1),
        "dias_ate_90": dias_ate(tamanho * ALERTA_DE_DISCO),
        "dias_ate_cheio": dias_ate(tamanho),
    }


def reais(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
