from pathlib import Path

import pytest

from nucleo.ambiente import Ambiente
from nucleo.caminhos import INFRA
from nucleo.politica import aprovado, avaliar_manifesto, avaliar_terraform

BOM = Path(INFRA / "terraform" / "main.tf").read_text(encoding="utf-8")


def reprovadas(achados):
    return [achado.regra for achado in achados if not achado.passou]


def test_terraform_do_projeto_passa():
    assert aprovado(avaliar_terraform(BOM))


@pytest.mark.parametrize("de, para, regra", [
    ('"sa-east-1"', '"us-east-1"', "região"),
    ('region = "sa-east-1"', "", "região"),
    ('"sa-east-1"', "var.regiao", "região"),
    ("rio-manso-portal-registros", "meus-registros", "nome do balde"),
    ("block_public_policy     = true", "block_public_policy     = false", "privacidade"),
    ("restrict_public_buckets = true", "", "privacidade"),
    ("aws_s3_bucket.registros.id\n  block_public_acls", "aws_s3_bucket.outro.id\n  block_public_acls", "privacidade"),
])
def test_cada_regra_reprova_o_seu_caso(de, para, regra):
    alterado = BOM.replace("bucket                  =", "bucket =").replace("block_public_acls       =", "block_public_acls =").replace(de, para)
    assert alterado != BOM
    assert reprovadas(avaliar_terraform(alterado)) == [regra]


@pytest.mark.parametrize("trecho, regra", [
    ('resource "aws_instance" "a" {\n instance_type = "m6g.4xlarge"\n}', "tamanho de máquina"),
    ('resource "aws_db_instance" "a" {\n instance_class = "db.m6g.metal"\n}', "tamanho de máquina"),
    ('resource "aws_security_group" "a" {\n ingress {\n cidr_blocks = ["10.0.0.0/8", "0.0.0.0/0"]\n }\n}', "entrada de rede"),
    ('resource "aws_security_group" "a" {\n ingress {\n ipv6_cidr_blocks = ["::/0"]\n }\n}', "entrada de rede"),
    ('resource "aws_vpc_security_group_ingress_rule" "a" {\n cidr_ipv4 = "0.0.0.0/0"\n}', "entrada de rede"),
    ('resource "aws_security_group_rule" "a" {\n type = "ingress"\n cidr_blocks = ["0.0.0.0/0"]\n}', "entrada de rede"),
    ('resource "aws_s3_bucket_acl" "a" {\n acl = "public-read"\n}', "privacidade"),
])
def test_recurso_perigoso_reprova(trecho, regra):
    assert reprovadas(avaliar_terraform(BOM + trecho)) == [regra]


def test_saida_aberta_e_comentario_nao_reprovam():
    saida = '# nunca use 0.0.0.0/0 na entrada\nresource "aws_security_group" "a" {\n egress {\n cidr_blocks = ["0.0.0.0/0"]\n }\n}'
    assert aprovado(avaliar_terraform(BOM + saida))


def test_terraform_quebrado_vira_achado_e_nao_erro():
    assert reprovadas(avaliar_terraform('resource "aws_s3_bucket" {')) == ["sintaxe"]


def test_manifestos_no_ar():
    vigentes = Ambiente().vigentes
    assert aprovado(avaliar_manifesto(vigentes["agendamento"]))
    assert reprovadas(avaliar_manifesto(vigentes["segunda-via"])) == ["imagem"]


@pytest.mark.parametrize("de, para, regra", [
    ("namespace: portal", "namespace: kube-system", "namespace"),
    ("nginx:1.27-alpine", "nginx:latest", "imagem"),
    ("readinessProbe:", "livenessProbe:", "sonda de prontidão"),
    ("limits: { cpu: 100m, memory: 48Mi }", "limits: { cpu: 100m }", "limites"),
    ("kind: Service", "kind: ClusterRoleBinding", "tipos"),
    ("    spec:\n      containers:", "    spec:\n      hostNetwork: true\n      containers:", "privilégio"),
    ("          image:", "          securityContext: { privileged: true }\n          image:", "privilégio"),
    ("      containers:", "      initContainers: [{ name: a, image: 'curl:latest', resources: {limits: {cpu: 1, memory: 1}} }]\n      containers:", "imagem"),
])
def test_manifesto_perigoso_reprova(de, para, regra):
    bom = Ambiente().vigentes["agendamento"]
    assert de in bom
    assert reprovadas(avaliar_manifesto(bom.replace(de, para))) == [regra]


@pytest.mark.parametrize("texto", ["", "oi", "a: [", "kind: Deployment", "kind: Deployment\nmetadata: {}\nspec: 3", "- 1\n- 2"])
def test_manifesto_quebrado_vira_achado_e_nao_erro(texto):
    assert not aprovado(avaliar_manifesto(texto))
