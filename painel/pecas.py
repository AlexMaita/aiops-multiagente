"""Pedaços de HTML do painel. Tudo o que vem de modelo, arquivo ou pessoa passa por `esc` antes de entrar."""

import json
import re
from html import escape as esc

import streamlit as st

CARROS_NO_MAXIMO = 7
PEDIDOS_POR_CARRO = 70


def html(texto: str) -> None:
    st.html(texto)


def dia(iso: str) -> str:
    return "/".join(reversed(iso.split("-")))


def aviso_da_via(linhas: list[str]) -> str:
    """O painel de mensagem variável: a frase que resume a sala."""
    return '<div class="via-aviso" role="status">' + "".join(f"<p>{esc(linha)}</p>" for linha in linhas) + "</div>"


def monitor(numero: int, servico: dict, medida: dict, replicas: str, no_ar: bool) -> str:
    """Uma câmera da parede. A pista mostra o movimento: carros parados querem dizer pedidos sem resposta."""
    quantos = max(2, min(CARROS_NO_MAXIMO, round(medida["pedidos_por_minuto"] / PEDIDOS_POR_CARRO)))
    carros = "".join(f'<i class="carro" style="--n:{n};--de:{quantos}"></i>' for n in range(quantos))
    situacao = "no ar" if no_ar else "parado"
    numeros = [
        (f"{medida['pedidos_por_minuto']}", "pedidos por minuto"),
        (f"{medida['erro_porcento']:.1f}%".replace(".", ","), "com erro"),
        (f"{medida['p95_ms']} ms", "resposta"),
    ]
    return (
        f'<article class="monitor {"livre" if no_ar else "preso"}">'
        f'<header><span class="camera">câmera {numero}</span><h3>{esc(servico["titulo"])}</h3>'
        f'<span class="farol">{situacao}</span></header>'
        f'<div class="pista" role="img" aria-label="Pista {"com movimento livre" if no_ar else "bloqueada, com fila parada"}">{carros}<b class="barreira"></b></div>'
        f'<dl>{"".join(f"<div><dt>{rotulo}</dt><dd>{valor}</dd></div>" for valor, rotulo in numeros)}</dl>'
        f'<p class="replicas">{esc(replicas)}</p></article>'
    )


def parede(monitores: list[str]) -> str:
    return f'<section class="parede" aria-label="Estado dos serviços">{"".join(monitores)}</section>'


def mesas(papeis: list[str], ativo: str | None) -> str:
    """Quem está com a tarefa. A marca vai em texto também, para não depender só da cor."""
    itens = "".join(
        f'<li class="{"ativa" if papel == ativo else ""}">{esc(papel)}<small>{"com a tarefa" if papel == ativo else "aguarda"}</small></li>'
        for papel in papeis
    )
    return f'<ul class="mesas">{itens}</ul>'


def linha_do_tempo(passos: list[dict], ate: int | None = None) -> str:
    """Os passos da execução em ordem. O detalhe de cada um abre com clique ou teclado."""
    visiveis = passos[:ate] if ate else passos
    itens = []
    for n, passo in enumerate(visiveis, start=1):
        titulo, detalhe = _descrever(passo)
        atual = ' aria-current="step"' if n == len(visiveis) else ""
        itens.append(
            f'<li class="{passo["tipo"]}"{atual}><details><summary><span class="quem">{esc(passo["quem"])}</span> {titulo}</summary>'
            f"<pre>{esc(detalhe)}</pre></details></li>"
        )
    return f'<ol class="radio">{"".join(itens)}</ol>'


def _descrever(passo: dict) -> tuple[str, str]:
    detalhe = passo["detalhe"]
    if passo["tipo"] == "ferramenta":
        argumentos = json.dumps(detalhe["argumentos"], ensure_ascii=False, indent=1) if detalhe["argumentos"] else "sem argumentos"
        curtos = ", ".join(valor for valor in detalhe["argumentos"].values() if isinstance(valor, str) and len(valor) <= 30)
        return f"usou <code>{esc(passo['resumo'])}</code> {esc(curtos)}", f"Pediu:\n{argumentos}\n\nRecebeu:\n{detalhe['resultado']}"
    if passo["tipo"] == "delegacao":
        return f"passou para <strong>{esc(detalhe['para'])}</strong>", detalhe["tarefa"]
    if passo["tipo"] == "modelo":
        return "respondeu", detalhe["texto"]
    resumo = passo["resumo"]
    return esc(resumo[:1].lower() + resumo[1:]), detalhe.get("aviso") or json.dumps(detalhe, ensure_ascii=False, indent=1)


def conferencia(itens: list[dict]) -> str:
    linhas = "".join(
        f'<li class="{"certo" if item["passou"] else "errado"}"><b>{"certo" if item["passou"] else "errado"}</b> {esc(item["item"])}</li>' for item in itens
    )
    return f'<ul class="conferencia">{linhas}</ul>'


def texto_do_modelo(texto: str) -> str:
    """Só título, negrito e código viram marcação. Link e imagem do modelo continuam texto: o navegador não busca nada."""
    seguro = esc(texto.strip())
    seguro = re.sub(r"^#+\s*(.+)$", r"<strong>\1</strong>", seguro, flags=re.MULTILINE)
    seguro = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", seguro)
    seguro = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", seguro)
    return f'<div class="resposta">{seguro}</div>'


def fala(quem: str, texto: str) -> str:
    return f'<div class="fala"><b>{esc(quem)}</b><p>{esc(texto)}</p></div>'


def tabela(colunas: list[str], linhas: list[list[str]]) -> str:
    """Em tela estreita cada linha vira um bloco, com o nome da coluna ao lado do valor."""
    cabeca = "".join(f"<th scope='col'>{esc(coluna)}</th>" for coluna in colunas)
    corpo = "".join(
        "<tr>" + "".join(f'<td data-coluna="{esc(coluna)}">{esc(str(valor))}</td>' for coluna, valor in zip(colunas, linha)) + "</tr>" for linha in linhas
    )
    return f'<table class="quadro"><thead><tr>{cabeca}</tr></thead><tbody>{corpo}</tbody></table>'
