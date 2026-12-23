"""Regras da casa, conferidas por código. O avaliador de políticas do painel e os agentes usam as mesmas funções."""

import re
from dataclasses import dataclass

import hcl2
import yaml

REGIAO = "sa-east-1"
NOME_DE_BALDE = re.compile(r"rio-manso-[a-z0-9]+(-[a-z0-9]+)+")
INSTANCIA_GRANDE = re.compile(r"\.(\d*xlarge|metal)")
IMAGENS_APROVADAS = ["nginx:1.27-alpine", "postgres:17-alpine"]
ESPACO = "portal"
MUNDO = {"0.0.0.0/0", "::/0"}
BLOQUEIO_PUBLICO = ("block_public_acls", "block_public_policy", "ignore_public_acls", "restrict_public_buckets")

TEXTOS = {
    "nome": "Todo balde começa com rio-manso-, em minúsculas, seguido do sistema e do uso. Exemplo: rio-manso-ouvidoria-anexos.",
    "regiao": f"Tudo fica em {REGIAO}, escrita por extenso no bloco provider.",
    "privacidade": "Balde nunca é público: os quatro bloqueios de acesso público ficam em true, com versionamento e criptografia ligados.",
    "imagens": f"Só entram imagens do catálogo: {', '.join(IMAGENS_APROVADAS)}. A etiqueta latest é proibida.",
    "manifesto": f"Só Deployment e Service, no namespace {ESPACO}, com readinessProbe e limites de cpu e memória, sem privilégio.",
}


@dataclass
class Achado:
    regra: str
    passou: bool
    detalhe: str


def consultar(assunto: str) -> str:
    texto = TEXTOS.get(assunto.strip().lower().replace("ã", "a"))
    return texto or f"Assunto desconhecido: {assunto}. Assuntos: {', '.join(TEXTOS)}."


def avaliar_terraform(texto: str) -> list[Achado]:
    try:
        blocos = _sem_aspas(hcl2.loads(texto + "\n"))
    except Exception as erro:  # o leitor não tem uma classe própria de erro
        return [Achado("sintaxe", False, f"O Terraform não pôde ser lido: {str(erro).splitlines()[0]}")]
    recursos = [
        (tipo, nome, corpo)
        for bloco in blocos.get("resource", [])
        for tipo, nomes in bloco.items()
        for nome, corpo in nomes.items()
    ]
    return [
        _regiao(blocos),
        _nomes(recursos),
        _privacidade(recursos),
        _tamanho(recursos),
        _entrada(recursos),
    ]


def _sem_aspas(valor):
    if isinstance(valor, dict):
        return {_sem_aspas(chave): _sem_aspas(item) for chave, item in valor.items() if not chave.startswith("__")}
    if isinstance(valor, list):
        return [_sem_aspas(item) for item in valor]
    if isinstance(valor, str) and len(valor) > 1 and valor[0] == valor[-1] == '"':
        return valor[1:-1]
    return valor


def _regiao(blocos: dict) -> Achado:
    regioes = [corpo.get("region") for bloco in blocos.get("provider", []) for corpo in bloco.values()]
    if not regioes:
        return Achado("região", False, "Falta o bloco provider com a região.")
    erradas = [str(regiao) for regiao in regioes if regiao != REGIAO]
    return Achado("região", not erradas, f"Região {erradas[0]}, esperada {REGIAO}." if erradas else REGIAO)


def _nomes(recursos: list) -> Achado:
    nomes = [str(corpo.get("bucket")) for tipo, _, corpo in recursos if tipo == "aws_s3_bucket"]
    errados = [nome for nome in nomes if not NOME_DE_BALDE.fullmatch(nome)]
    if errados:
        return Achado("nome do balde", False, f"{errados[0]} não segue o padrão rio-manso-sistema-uso.")
    return Achado("nome do balde", True, ", ".join(nomes) or "nenhum balde")


def _privacidade(recursos: list) -> Achado:
    baldes = {nome: str(corpo.get("bucket")) for tipo, nome, corpo in recursos if tipo == "aws_s3_bucket"}
    for tipo, nome, corpo in recursos:
        if "public" in str(corpo.get("acl", "")):
            return Achado("privacidade", False, f"{nome} usa a permissão {corpo['acl']}.")
    bloqueios = [corpo for tipo, _, corpo in recursos if tipo == "aws_s3_bucket_public_access_block"]
    for nome, balde in baldes.items():
        fechado = any(
            (f"aws_s3_bucket.{nome}." in str(corpo.get("bucket")) or corpo.get("bucket") == balde)
            and all(corpo.get(campo) is True for campo in BLOQUEIO_PUBLICO)
            for corpo in bloqueios
        )
        if not fechado:
            return Achado("privacidade", False, f"{balde} não tem os quatro bloqueios de acesso público.")
    return Achado("privacidade", True, "acesso público bloqueado" if baldes else "nenhum balde")


def _tamanho(recursos: list) -> Achado:
    for tipo, nome, corpo in recursos:
        tamanho = str(corpo.get("instance_type") or corpo.get("instance_class") or "")
        if INSTANCIA_GRANDE.search(tamanho):
            return Achado("tamanho de máquina", False, f"{nome} pede {tamanho}. O maior permitido é large.")
    return Achado("tamanho de máquina", True, "nenhuma máquina acima de large")


def _entrada(recursos: list) -> Achado:
    for tipo, nome, corpo in recursos:
        regras = []
        if tipo == "aws_security_group":
            regras = [corpo["ingress"]] if isinstance(corpo.get("ingress"), dict) else corpo.get("ingress") or []
        elif tipo == "aws_vpc_security_group_ingress_rule" or (tipo == "aws_security_group_rule" and corpo.get("type") == "ingress"):
            regras = [corpo]
        if any(MUNDO & _faixas(regra) for regra in regras):
            return Achado("entrada de rede", False, f"{nome} aceita conexão de qualquer endereço.")
    return Achado("entrada de rede", True, "nenhuma entrada aberta para o mundo")


def _faixas(regra: dict) -> set[str]:
    listas = [regra.get("cidr_blocks") or [], regra.get("ipv6_cidr_blocks") or []]
    return {str(faixa) for lista in listas for faixa in lista} | {str(regra.get("cidr_ipv4")), str(regra.get("cidr_ipv6"))}


def ler_manifesto(texto: str) -> list[dict]:
    """Lista de objetos do YAML. Levanta ValueError com um motivo que dá para mostrar na tela."""
    try:
        objetos = [objeto for objeto in yaml.safe_load_all(texto) if objeto is not None]
    except yaml.YAMLError as erro:
        raise ValueError(f"O YAML não pôde ser lido: {str(erro).splitlines()[0]}") from erro
    if not objetos or not all(isinstance(objeto, dict) and "kind" in objeto for objeto in objetos):
        raise ValueError("O texto não é um manifesto do Kubernetes: falta o campo kind.")
    return objetos


def avaliar_manifesto(texto: str) -> list[Achado]:
    try:
        objetos = ler_manifesto(texto)
        cargas = [objeto["spec"]["template"]["spec"] for objeto in objetos if objeto["kind"] == "Deployment"]
        containers = [c for carga in cargas for c in carga["containers"] + (carga.get("initContainers") or [])]
        tipos = sorted({objeto["kind"] for objeto in objetos})
        fora = [str(o["metadata"].get("namespace")) for o in objetos if o["metadata"].get("namespace") != ESPACO]
        imagens = [str(container.get("image")) for container in containers]
        sem_sonda = [c.get("name") for carga in cargas for c in carga["containers"] if not c.get("readinessProbe")]
        sem_limite = [c.get("name") for c in containers if not {"cpu", "memory"} <= set((c.get("resources") or {}).get("limits") or {})]
        privilegio = any((c.get("securityContext") or {}).get("privileged") for c in containers) or any(
            carga.get("hostNetwork") or carga.get("hostPID") or any("hostPath" in v for v in carga.get("volumes") or [])
            for carga in cargas
        )
    except ValueError as erro:
        return [Achado("sintaxe", False, str(erro))]
    except (KeyError, TypeError, AttributeError) as erro:
        return [Achado("estrutura", False, f"Falta uma parte do manifesto: {erro}.")]
    estranhos = [tipo for tipo in tipos if tipo not in ("Deployment", "Service")]
    reprovadas = [imagem for imagem in imagens if imagem not in IMAGENS_APROVADAS]
    return [
        Achado("tipos", not estranhos, f"{estranhos[0]} não é permitido." if estranhos else ", ".join(tipos)),
        Achado("namespace", not fora, f"Namespace {fora[0]}, esperado {ESPACO}." if fora else ESPACO),
        Achado("imagem", not reprovadas, f"{reprovadas[0]} não está no catálogo." if reprovadas else ", ".join(imagens)),
        Achado("sonda de prontidão", not sem_sonda, f"{sem_sonda[0]} não tem readinessProbe." if sem_sonda else "presente"),
        Achado("limites", not sem_limite, f"{sem_limite[0]} não limita cpu e memória." if sem_limite else "cpu e memória"),
        Achado("privilégio", not privilegio, "acesso à máquina hospedeira" if privilegio else "nenhum acesso à máquina hospedeira"),
    ]


def aprovado(achados: list[Achado]) -> bool:
    return all(achado.passou for achado in achados)


def resumir(achados: list[Achado]) -> str:
    return "\n".join(f"{'passou' if a.passou else 'FALHOU'}: {a.regra}. {a.detalhe}" for a in achados)
