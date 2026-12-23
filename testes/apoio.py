"""Modelo e containers de mentira, para os testes nunca chamarem rede, modelo ou Docker."""

import json

from nucleo import quieto  # noqa: F401  (antes do CrewAI)
from crewai import BaseLLM
from pydantic import PrivateAttr

from nucleo.ambiente import Ambiente
from nucleo.containers import Saida

PODS_NO_COMECO = """NAME                          READY   STATUS             RESTARTS   AGE
agendamento-6d5f7c9b8-abcde   1/1     Running            0          2m
ouvidoria-7c8d9f6b5-fghij     1/1     Running            0          2m
segunda-via-5b6c7d8f9-klmno   0/1     ImagePullBackOff   0          2m"""
EVENTOS = """LAST SEEN   TYPE      REASON   OBJECT                            MESSAGE
1m          Warning   Failed   pod/segunda-via-5b6c7d8f9-klmno   Failed to pull image "nginx:1.72-alpine": not found
1m          Normal    Pulled   pod/agendamento-6d5f7c9b8-abcde   Successfully pulled image"""


class ModeloFalso(BaseLLM):
    """Devolve as falas na ordem. Uma fala é um texto ou uma lista de (ferramenta, argumentos)."""

    _falas: list = PrivateAttr()
    _ao_chamar: object = PrivateAttr(default=None)
    _erro: Exception | None = PrivateAttr(default=None)
    _pedidos: list = PrivateAttr(default_factory=list)

    def __init__(self, *falas):
        super().__init__(model="falso", context_window_size=32_768)
        self._falas = list(falas)

    @property
    def pedidos(self) -> list:
        return self._pedidos

    def get_input_tokens_count(self, messages, tools=None, response_model=None) -> int:
        return 0

    def supports_function_calling(self) -> bool:
        return True

    def supports_stop_words(self) -> bool:
        return False

    def ao_chamar(self, funcao) -> None:
        self._ao_chamar = funcao

    def parar(self, erro) -> None:
        self._erro = erro

    def call(self, messages, tools=None, callbacks=None, available_functions=None, from_task=None, from_agent=None, response_model=None):
        if self._erro:
            raise self._erro
        self._pedidos.append(messages)
        fala = self._falas.pop(0)
        chamadas = [
            {"id": f"c{len(self._pedidos)}{n}", "type": "function", "function": {"name": nome, "arguments": json.dumps(argumentos)}}
            for n, (nome, argumentos) in enumerate(fala if isinstance(fala, list) else [])
        ]
        resposta = {"texto": "" if chamadas else fala, "ferramentas": chamadas, "tokens": [10, 5], "segundos": 0.1}
        if self._ao_chamar:
            self._ao_chamar(from_agent, resposta)
        return chamadas or fala


class ContainersFalsos:
    """Responde por operação. Depois de um 'kubernetes aplicar', a segunda via aparece pronta."""

    def __init__(self, **respostas):
        self.respostas = {
            "kubernetes pods": Saida(0, PODS_NO_COMECO),
            "kubernetes eventos": Saida(0, EVENTOS),
            "kubernetes ensaiar": Saida(0, "deployment.apps/x configured (server dry run)"),
            "terraform planejar remoção": Saida(0, "aws_s3_bucket.registros: Refreshing state...\nPlan: 0 to add, 0 to change, 4 to destroy."),
            "terraform remover": Saida(0, "Destroy complete! Resources: 4 destroyed."),
            **{nome.replace("_", " "): saida for nome, saida in respostas.items()},
        }
        self.chamadas = []

    def rodar(self, operacao, arquivos=None, momento=""):
        self.chamadas.append(operacao)
        if operacao == "kubernetes aplicar":
            self.respostas["kubernetes pods"] = Saida(0, PODS_NO_COMECO.replace("0/1     ImagePullBackOff", "1/1     Running         "))
            return Saida(0, "deployment.apps/segunda-via configured")
        return self.respostas[operacao]


def corrigido() -> str:
    return Ambiente().vigentes["segunda-via"].replace("1.72-alpine", "1.27-alpine")
