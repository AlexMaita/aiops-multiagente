"""Explorador de baldes: boto3 contra o LocalStack. Sem ele, o painel mostra a listagem gravada."""

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from nucleo import configuracao, politica
from nucleo.caminhos import GRAVACOES
from nucleo.gravacoes import Gravacoes

BLOQUEIO = {"BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True}


class BaldeRecusado(ValueError):
    pass


def cliente():
    # "test" é a credencial de mentira que o LocalStack aceita. O endereço é fixo no próprio computador.
    return boto3.client(
        "s3", endpoint_url=configuracao.LOCALSTACK_URL, region_name=politica.REGIAO, aws_access_key_id="test", aws_secret_access_key="test",
        config=Config(connect_timeout=1, read_timeout=5, retries={"max_attempts": 0}, s3={"addressing_style": "path"}),
    )


def ligado(s3) -> bool:
    try:
        s3.list_buckets()
        return True
    except (BotoCoreError, ClientError):
        return False


def listar(s3) -> list[dict]:
    return [_descrever(s3, balde["Name"]) for balde in s3.list_buckets()["Buckets"]]


def ler_gravada(com_registros: bool) -> dict:
    """A lista de verdade, lida do LocalStack antes ou depois da remoção do balde de registros."""
    return Gravacoes(GRAVACOES / "baldes.json").buscar(_situacao(com_registros)) or {"gravado_em": None, "baldes": []}


def gravar(com_registros: bool, lista: list[dict]) -> None:
    Gravacoes(GRAVACOES / "baldes.json").guardar(_situacao(com_registros), {"baldes": lista})


def _situacao(com_registros: bool) -> str:
    return "com o balde de registros" if com_registros else "sem o balde de registros"


def _descrever(s3, nome: str) -> dict:
    objetos = s3.list_objects_v2(Bucket=nome)
    return {
        "nome": nome,
        "versionado": s3.get_bucket_versioning(Bucket=nome).get("Status") == "Enabled",
        "criptografado": _existe(lambda: s3.get_bucket_encryption(Bucket=nome)),
        "privado": _existe(lambda: s3.get_public_access_block(Bucket=nome)["PublicAccessBlockConfiguration"] == BLOQUEIO),
        "objetos": objetos.get("KeyCount", 0),
    }


def _existe(consulta) -> bool:
    try:
        return bool(consulta())
    except ClientError:
        return False


def criar(s3, nome: str) -> dict:
    """Só cria o que a política aceita, e já fecha, versiona e criptografa."""
    if not politica.NOME_DE_BALDE.fullmatch(nome):
        raise BaldeRecusado(politica.TEXTOS["nome"])
    try:
        s3.create_bucket(Bucket=nome, CreateBucketConfiguration={"LocationConstraint": politica.REGIAO})
    except ClientError as erro:
        raise BaldeRecusado(f"O LocalStack recusou: {erro.response['Error']['Message']}") from erro
    s3.put_public_access_block(Bucket=nome, PublicAccessBlockConfiguration=BLOQUEIO)
    s3.put_bucket_versioning(Bucket=nome, VersioningConfiguration={"Status": "Enabled"})
    regra = {"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}
    s3.put_bucket_encryption(Bucket=nome, ServerSideEncryptionConfiguration={"Rules": [regra]})
    return _descrever(s3, nome)
