"""O que acontece depois de uma aprovação. Só o painel e o terminal da pessoa importam este arquivo; as ferramentas, não."""

from ferramentas.cluster import APLICAR, REMOVER, arquivos_do_balde, plano_de_remocao


class AcaoFalhou(Exception):
    pass


def _aplicar_manifesto(sala, pedido: dict) -> str:
    saida = sala.containers.rodar("kubernetes aplicar", {"manifesto.yaml": pedido["conteudo"]})
    if saida.codigo != 0:
        raise AcaoFalhou(f"O Kubernetes recusou: {saida.texto[:400]}")
    sala.ambiente.trocar_manifesto(pedido["alvo"], pedido["conteudo"])
    return saida.texto


def _remover_balde(sala, pedido: dict) -> str:
    if not sala.ambiente.balde_existe:
        raise AcaoFalhou(f"O balde {pedido['alvo']} já foi removido por outro pedido.")
    if plano_de_remocao(sala) != pedido["conteudo"]:
        raise AcaoFalhou("O plano de remoção de agora não é o que foi aprovado. Nada foi removido.")
    saida = sala.containers.rodar("terraform remover", arquivos_do_balde())
    if saida.codigo != 0:
        raise AcaoFalhou(f"O Terraform não removeu: {saida.texto[-400:]}")
    sala.ambiente.remover_balde()
    return saida.texto


ACOES = {APLICAR: _aplicar_manifesto, REMOVER: _remover_balde}


def decidir(sala, numero: int, aprovar: bool, pessoa: str, selo_visto: str) -> dict:
    """Registra a decisão da pessoa e, se for sim, executa na hora o conteúdo aprovado."""
    pedido = sala.aprovacoes.decidir(numero, aprovar, pessoa, selo_visto)
    if not aprovar:
        return pedido
    return sala.aprovacoes.executar(numero, lambda aprovado: ACOES[aprovado["acao"]](sala, aprovado))
