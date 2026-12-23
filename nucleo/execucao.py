"""Roda um laboratório do começo ao fim e devolve tudo o que aconteceu, no mesmo formato da gravação."""

import datetime
import importlib.util
import json
import re
from pathlib import Path

from nucleo.caminhos import ESTADO, LABORATORIOS


def pastas() -> dict[int, Path]:
    return {int(pasta.name[:2]): pasta for pasta in sorted(LABORATORIOS.glob("[0-9][0-9]-*"))}


def carregar(numero: int):
    """As pastas têm número e hífen no nome, então a equipe é carregada pelo caminho do arquivo."""
    from nucleo import quieto  # noqa: F401  (antes do CrewAI)

    especificacao = importlib.util.spec_from_file_location(f"laboratorio_{numero:02}", pastas()[numero] / "equipe.py")
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


def ler_gravada(numero: int) -> dict | None:
    caminho = pastas()[numero] / "saida.json"
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else None


def rodar(numero: int, modelo, containers=None, estado: Path = ESTADO, ambiente=None, **opcoes) -> dict:
    from nucleo.sala import Sala

    equipe = carregar(numero)
    execucao = f"{numero:02}-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}"
    sala = Sala(execucao, estado, containers, ambiente, modelo)
    uso = {"chamadas": 0, "tokens": 0, "segundos": 0.0}
    modelo.ao_chamar(lambda agente, resposta: _anotar_resposta(sala, uso, agente, resposta))
    resultado = str(equipe.montar(sala, **opcoes).kickoff())
    passos = [_passo(linha) for linha in sala.trilha.ler(execucao)]
    return {
        "numero": numero,
        "titulo": equipe.TITULO,
        "execucao": execucao,
        "modelo": modelo.model,
        "resposta": resultado,
        "passos": passos,
        "arquivos": {arquivo.name: arquivo.read_text(encoding="utf-8") for arquivo in sorted(sala.pasta.glob("*")) if arquivo.is_file()},
        "pedidos": [{c: p[c] for c in ("numero", "quem", "acao", "alvo", "motivo", "conteudo", "selo")} for p in sala.aprovacoes.listar(execucao)],
        "conferencia": [{"item": item, "passou": bool(passou)} for item, passou in equipe.conferir(sala, resultado, passos)],
        "uso": {**uso, "segundos": round(uso["segundos"], 1)},
    }


def _passo(linha: dict) -> dict:
    return {campo: linha[campo] for campo in ("quem", "tipo", "resumo", "detalhe")}


def _anotar_resposta(sala, uso: dict, agente, resposta: dict) -> None:
    from nucleo.modelo import DELEGAR

    uso["chamadas"] += 1
    uso["tokens"] += sum(resposta["tokens"])
    uso["segundos"] += resposta["segundos"]
    quem = agente.role if agente else "Equipe"
    for pedido in resposta["ferramentas"]:
        if pedido["function"]["name"] in DELEGAR:
            argumentos = _ler_argumentos(pedido["function"]["arguments"])
            para = str(argumentos.get("coworker", "ninguém"))
            sala.anotar(quem, "delegacao", f"Passou para {para}", para=para, tarefa=argumentos.get("task") or argumentos.get("question") or "")
    if not resposta["ferramentas"]:
        sala.anotar(quem, "modelo", "Respondeu", texto=resposta["texto"])


def _ler_argumentos(texto: str) -> dict:
    try:
        lidos = json.loads(texto)
    except json.JSONDecodeError:
        return {}
    return lidos if isinstance(lidos, dict) else {}


def em_markdown(e: dict) -> str:
    """A versão da saída para ler no GitHub."""
    certos = sum(item["passou"] for item in e["conferencia"])
    partes = [
        f"# Saída: {e['titulo']}",
        f"Execução real com `{e['modelo']}`, gravada em {e['gravado_em']}. {e['uso']['chamadas']} idas ao modelo, "
        f"{e['uso']['tokens']} tokens, {e['uso']['segundos']} s de modelo.",
        f"## Conferência: {certos} de {len(e['conferencia'])}",
        "\n".join(f"- [{'x' if item['passou'] else ' '}] {item['item']}" for item in e["conferencia"]),
        "## Passos",
        "\n".join(f"{n}. **{p['quem']}**: {_em_uma_linha(p)}" for n, p in enumerate(e["passos"], start=1)),
        "## Resposta",
        "\n".join(f"> {linha}" for linha in e["resposta"].splitlines()),
    ]
    for nome, conteudo in e["arquivos"].items():
        cerca = "````" if "```" in conteudo else "```"
        partes += [f"## Arquivo gravado: {nome}", f"{cerca}{Path(nome).suffix[1:]}\n{conteudo.rstrip()}\n{cerca}"]
    return "\n\n".join(partes) + "\n"


def _em_uma_linha(passo: dict) -> str:
    detalhe = passo["detalhe"]
    if passo["tipo"] == "ferramenta":
        curtos = {nome: _cortar(str(valor), 60) for nome, valor in detalhe["argumentos"].items()}
        return f"`{passo['resumo']}` {json.dumps(curtos, ensure_ascii=False) if curtos else ''} devolveu: {_cortar(detalhe['resultado'], 160)}"
    if passo["tipo"] == "delegacao":
        return f"{passo['resumo']}: {_cortar(detalhe['tarefa'], 160)}"
    if passo["tipo"] == "modelo":
        return f"escreveu: {_cortar(detalhe['texto'], 160)}"
    return passo["resumo"]


def _cortar(texto: str, limite: int) -> str:
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto if len(texto) <= limite else texto[:limite].rstrip() + "..."
