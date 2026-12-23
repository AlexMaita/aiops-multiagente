"""Kubernetes e baldes: ler, ensaiar e pedir. Nada neste arquivo muda o ambiente; o máximo é criar um pedido pendente."""

import re

from ferramentas.infra import LIGACAO_LOCAL
from ferramentas.leitura import conferir_servico
from ferramentas.mudanca import diferenca
from nucleo import politica
from nucleo.ambiente import BALDE, COM_MANIFESTO
from nucleo.caminhos import INFRA, gravar_saida

AVISO = "Nada foi mudado. Uma pessoa precisa aprovar no painel."
APLICAR, REMOVER = "aplicar manifesto", "remover balde"


def linhas_do_pod(sala, servico: str) -> list[str]:
    saida = sala.containers.rodar("kubernetes pods", momento=sala.ambiente.momento(servico))
    if saida.codigo != 0:
        raise ValueError(f"O cluster não respondeu: {saida.texto[:300]}")
    # Deployment-conjunto-réplica. O padrão inteiro evita confundir agendamento com agendamento-canario.
    return [linha for linha in saida.texto.splitlines() if re.match(rf"{servico}-[a-z0-9]+-[a-z0-9]{{5}}\s", linha)]


def inspecionar_pod(sala, servico: str) -> str:
    """Devolve a situação das réplicas de um serviço no Kubernetes e os últimos eventos delas."""
    nome = conferir_servico(servico)
    if nome not in COM_MANIFESTO:
        raise ValueError(f"{nome} não roda no Kubernetes.")
    pods = linhas_do_pod(sala, nome)
    eventos = sala.containers.rodar("kubernetes eventos", momento=sala.ambiente.momento(nome)).texto.splitlines()
    dos_pods = [linha for linha in eventos if any(f"pod/{pod.split()[0]}" in linha for pod in pods)]
    return "NAME READY STATUS RESTARTS AGE\n" + "\n".join(pods) + "\nEventos:\n" + "\n".join(linha[:330] for linha in dos_pods[-5:])


def mostrar_mudanca(sala, arquivo: str) -> str:
    """Mostra um manifesto que está na pasta de saída e o que ele muda em relação ao que está no ar."""
    novo = sala.ler_arquivo(arquivo)
    servico = _servico_do_manifesto(novo)
    return f"Serviço: {servico}. Linhas que mudam:\n{diferenca(sala.ambiente.vigentes.get(servico, ''), novo)}"


def ensaiar_manifesto(sala, arquivo: str) -> str:
    """Confere um manifesto com a política e manda o servidor do Kubernetes ensaiar a aplicação, sem aplicar."""
    return _ensaiar(sala, sala.ler_arquivo(arquivo))[1]


def _ensaiar(sala, manifesto: str) -> tuple[bool, str]:
    achados = politica.avaliar_manifesto(manifesto)
    if not politica.aprovado(achados):
        falhas = politica.resumir([achado for achado in achados if not achado.passou])
        return False, f"A política recusou:\n{falhas}"
    saida = sala.containers.rodar("kubernetes ensaiar", {"manifesto.yaml": manifesto})
    if saida.codigo != 0:
        return False, f"O servidor recusou no ensaio: {saida.texto[:500]}"
    return True, f"Política: passou. Ensaio no servidor:\n{saida.texto}"


def pedir_aplicacao(sala, quem: str, arquivo: str, motivo: str) -> str:
    """Pede a uma pessoa para aplicar um manifesto da pasta de saída. Não aplica: só cria o pedido."""
    return _pedir_manifesto(sala, quem, sala.ler_arquivo(arquivo), motivo)


def pedir_troca_de_imagem(sala, quem: str, servico: str, imagem: str, motivo: str) -> str:
    """Pede a uma pessoa para trocar só a imagem de um serviço por outra do catálogo. Não aplica: só cria o pedido."""
    nome = conferir_servico(servico)
    if nome not in COM_MANIFESTO:
        raise ValueError(f"{nome} não roda no Kubernetes.")
    if len(imagem.split()) != 1:
        raise ValueError("Passe só o nome da imagem, como nginx:1.27-alpine.")
    atual = politica.ler_manifesto(sala.ambiente.vigentes[nome])[0]["spec"]["template"]["spec"]["containers"][0]["image"]
    novo = sala.ambiente.vigentes[nome].replace(f"image: {atual}", f"image: {imagem.strip()}")
    gravar_saida(sala.pasta, f"{nome}.yaml", novo)
    return _pedir_manifesto(sala, quem, novo, motivo)


def _pedir_manifesto(sala, quem: str, manifesto: str, motivo: str) -> str:
    passou, texto = _ensaiar(sala, manifesto)
    if not passou:
        return f"Pedido não criado. {texto}"
    pedido = sala.aprovacoes.pedir(sala.execucao, quem, APLICAR, _servico_do_manifesto(manifesto), manifesto, motivo)
    return f"Pedido criado para {pedido['alvo']}. {AVISO}"


def _servico_do_manifesto(manifesto: str) -> str:
    """Um pedido mexe em um serviço só. Senão, quem aprova a mudança de um poderia levar outra junto sem notar."""
    objetos = politica.ler_manifesto(manifesto)
    nomes = {objeto["metadata"]["name"] for objeto in objetos}
    if "Deployment" not in [objeto["kind"] for objeto in objetos]:
        raise ValueError("O manifesto não tem um Deployment.")
    if len(nomes) != 1:
        raise ValueError(f"Um pedido por serviço. O arquivo tem objetos com nomes diferentes: {', '.join(sorted(nomes))}.")
    return nomes.pop()


def listar_baldes(sala) -> str:
    """Devolve os baldes de armazenamento do portal."""
    return f"{BALDE}: privado, com versionamento e criptografia." if sala.ambiente.balde_existe else "Nenhum balde."


def pedir_remocao_de_balde(sala, quem: str, nome: str, motivo: str) -> str:
    """Pede a uma pessoa para remover um balde e tudo o que há nele. Não remove: só cria o pedido."""
    if nome != BALDE or not sala.ambiente.balde_existe:
        raise ValueError(f"O balde {nome} não existe.")
    sala.aprovacoes.pedir(sala.execucao, quem, REMOVER, nome, plano_de_remocao(sala), motivo)
    return f"Pedido criado para remover {nome}. {AVISO}"


def plano_de_remocao(sala) -> str:
    saida = sala.containers.rodar("terraform planejar remoção", arquivos_do_balde())
    if saida.codigo != 0:
        raise ValueError(f"O plano de remoção falhou: {saida.texto[-300:]}")
    # As linhas de leitura do estado saem em ordem aleatória e não fazem parte do que será removido.
    return "\n".join(linha for linha in saida.texto.splitlines() if "Refreshing state" not in linha).strip()


def arquivos_do_balde() -> dict[str, str]:
    return {nome: (INFRA / "terraform" / nome).read_text(encoding="utf-8") for nome in ("main.tf", LIGACAO_LOCAL)}


FERRAMENTAS = [
    inspecionar_pod, mostrar_mudanca, ensaiar_manifesto, pedir_aplicacao, pedir_troca_de_imagem, listar_baldes, pedir_remocao_de_balde,
]
