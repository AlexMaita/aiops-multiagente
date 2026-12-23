"""Aba Políticas: cole um Terraform ou um manifesto e veja o que cada regra da casa diz."""

import streamlit as st

from nucleo import politica
from nucleo.ambiente import Ambiente
from nucleo.caminhos import INFRA
from painel import pecas

ABERTO = '''provider "aws" {
  region = "us-east-1"
}

resource "aws_s3_bucket" "fotos" {
  bucket = "fotos-do-portal"
}

resource "aws_security_group" "entrada" {
  name = "entrada"
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "servidor" {
  ami           = "ami-00000000"
  instance_type = "m6g.4xlarge"
}
'''


def _exemplos() -> dict:
    vigentes = Ambiente().vigentes
    return {
        "Terraform com cinco problemas": ("Terraform", ABERTO),
        "Terraform do balde de registros": ("Terraform", (INFRA / "terraform" / "main.tf").read_text(encoding="utf-8")),
        "Manifesto da segunda via, quebrado": ("Kubernetes", vigentes["segunda-via"]),
        "Manifesto do agendamento": ("Kubernetes", vigentes["agendamento"]),
    }


def mostrar() -> None:
    exemplos = _exemplos()
    st.write("São as mesmas funções que barram um agente. O texto é lido, nunca executado.")
    escolhido = st.selectbox("Começar por um exemplo", list(exemplos), key="exemplo-de-politica")
    tipo, texto = exemplos[escolhido]
    colado = st.text_area(f"Código ({tipo})", texto, height=380, key=f"codigo-{escolhido}", max_chars=20_000)
    if st.button("Avaliar", type="primary", key="avaliar"):
        achados = (politica.avaliar_terraform if tipo == "Terraform" else politica.avaliar_manifesto)(colado)
        falhas = sum(not achado.passou for achado in achados)
        if falhas:
            st.error(f"Reprovado em {falhas} de {len(achados)} regras.")
        else:
            st.success(f"Aprovado nas {len(achados)} regras.")
        pecas.html(pecas.conferencia([{"item": f"{a.regra}: {a.detalhe}", "passou": a.passou} for a in achados]))
