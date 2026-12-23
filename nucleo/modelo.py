"""O modelo de todos os agentes, configurado só aqui. Repete respostas gravadas ou chama um serviço no formato da OpenAI."""

import json
import time
import urllib.error
import urllib.request

from nucleo import quieto  # noqa: F401  (antes do CrewAI)
from crewai import BaseLLM
from pydantic import PrivateAttr

from nucleo import configuracao
from nucleo.caminhos import GRAVACOES
from nucleo.gravacoes import Gravacoes, SemGravacao, chave_de

TEMPO_LIMITE_S = 180
MAXIMO_DE_SAIDA = 1000
CONTEXTO = 4096


DELEGAR = ("delegate_work_to_coworker", "ask_question_to_coworker")


def uma_delegacao(ferramentas: list[dict]) -> list[dict]:
    """O CrewAI roda em paralelo as delegações da mesma resposta. Com um modelo local só, elas entram uma por vez."""
    if ferramentas and ferramentas[0]["function"]["name"] in DELEGAR:
        return ferramentas[:1]
    return ferramentas


class ErroDoModelo(Exception):
    pass


class LoteCompleto(Exception):
    """Usada só ao gravar: o modelo é descarregado da memória a cada lote."""


class ModeloDaSala(BaseLLM):
    """Com LLM_BASE_URL, chama o serviço quando não há gravação. Com `gravar`, guarda cada resposta nova."""

    gravar: bool = False
    limite_de_chamadas: int | None = None
    _gravacoes: Gravacoes = PrivateAttr()
    _ao_chamar: object = PrivateAttr(default=None)
    _erro: Exception | None = PrivateAttr(default=None)
    chamadas_novas: int = 0

    def __init__(self, gravacoes: Gravacoes | None = None, **campos):
        super().__init__(
            model=configuracao.LLM_MODEL,
            base_url=configuracao.LLM_BASE_URL or None,
            api_key=configuracao.LLM_API_KEY or None,
            temperature=0,
            # Só para o CrewAI não resumir a conversa por conta própria. O limite de verdade é conferido em _conferir.
            context_window_size=32_768,
            **campos,
        )
        self._gravacoes = gravacoes or Gravacoes(GRAVACOES / "modelo.json")

    def get_input_tokens_count(self, messages, tools=None, response_model=None) -> int:
        """O CrewAI usa esta conta só para adiar resultado grande de ferramenta. A do modelo vem em cada resposta."""
        return len(str(messages)) // 4

    def supports_function_calling(self) -> bool:
        return True

    def supports_stop_words(self) -> bool:
        return False

    def ao_chamar(self, funcao) -> None:
        """`funcao(agente, resposta)` é avisada de cada resposta. É assim que a trilha registra o que o modelo disse."""
        self._ao_chamar = funcao

    def parar(self, erro: Exception) -> None:
        """A próxima chamada, e todas depois dela, param com este erro. A delegação do CrewAI engole exceções; esta não."""
        self._erro = erro

    def call(self, messages, tools=None, callbacks=None, available_functions=None, from_task=None, from_agent=None, response_model=None):
        if self._erro:
            raise self._erro
        try:
            resposta = self._responder(self._montar_pedido(messages, tools))
        except Exception as erro:
            self.parar(erro)
            raise
        resposta = {**resposta, "ferramentas": uma_delegacao(resposta["ferramentas"])}
        if self._ao_chamar:
            self._ao_chamar(from_agent, resposta)
        return resposta["ferramentas"] or resposta["texto"]

    def _montar_pedido(self, messages, tools) -> dict:
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        campos = ("role", "content", "tool_calls", "tool_call_id", "name")
        pedido = {
            "model": self.model,
            "temperature": 0,
            "seed": 42,
            "max_tokens": MAXIMO_DE_SAIDA,
            "messages": [{campo: m[campo] for campo in campos if m.get(campo) is not None} for m in messages],
        }
        if tools:
            pedido["tools"] = tools
        return pedido

    def _responder(self, pedido: dict) -> dict:
        chave = chave_de(pedido)
        gravada = self._gravacoes.buscar(chave)
        if gravada:
            return gravada
        if not self.base_url:
            raise SemGravacao(
                "Não há resposta gravada para este pedido. Ligue um modelo: copie .env.example para .env e preencha "
                "LLM_BASE_URL e LLM_MODEL."
            )
        if self.limite_de_chamadas is not None and self.chamadas_novas >= self.limite_de_chamadas:
            raise LoteCompleto(f"{self.chamadas_novas} chamadas novas neste lote.")
        inicio = time.monotonic()
        corpo = self._chamar_duas_vezes(pedido)
        mensagem = corpo["choices"][0]["message"]
        resposta = {
            "modelo": self.model,
            "texto": (mensagem.get("content") or "").strip(),
            "ferramentas": [
                {"id": item["id"], "type": "function", "function": {campo: item["function"][campo] for campo in ("name", "arguments")}}
                for item in mensagem.get("tool_calls") or []
            ],
            "fim": corpo["choices"][0].get("finish_reason"),
            "tokens": [corpo["usage"]["prompt_tokens"], corpo["usage"]["completion_tokens"]],
            "segundos": round(time.monotonic() - inicio, 1),
        }
        self._conferir(resposta)
        self.chamadas_novas += 1
        if self.gravar:
            self._gravacoes.guardar(chave, resposta)
        return resposta

    def _conferir(self, resposta: dict) -> None:
        if sum(resposta["tokens"]) >= CONTEXTO:
            raise ErroDoModelo(f"O pedido passou de {CONTEXTO} tokens e o serviço cortou o começo. Diminua o texto das ferramentas.")

    def _chamar_duas_vezes(self, pedido: dict) -> dict:
        try:
            return self._chamar(pedido)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(3)
        try:
            return self._chamar(pedido)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as erro:
            raise ErroDoModelo(f"O serviço em {self.base_url} não respondeu: {erro}") from erro

    def _chamar(self, pedido: dict) -> dict:
        cabecalhos = {"content-type": "application/json"}
        if self.api_key:
            cabecalhos["authorization"] = f"Bearer {self.api_key}"
        requisicao = urllib.request.Request(f"{self.base_url}/chat/completions", json.dumps(pedido).encode(), cabecalhos)
        with urllib.request.urlopen(requisicao, timeout=TEMPO_LIMITE_S) as resposta:
            return json.load(resposta)
