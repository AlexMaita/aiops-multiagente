"""O que está no ar no portal: o manifesto vigente de cada serviço e se o balde de registros existe."""

import json
from pathlib import Path

from nucleo.caminhos import DADOS, INFRA
from nucleo.trilha import selar

SERVICOS = json.loads((DADOS / "servicos.json").read_text(encoding="utf-8"))
NOMES = [servico["nome"] for servico in SERVICOS]
COM_MANIFESTO = ["agendamento", "segunda-via", "ouvidoria"]
BALDE = "rio-manso-portal-registros"


class Ambiente:
    """Sem `caminho`, começa sempre da situação inicial e não guarda nada. É assim que cada laboratório roda."""

    def __init__(self, caminho: Path | None = None):
        self.caminho = caminho
        self.vigentes = {nome: (INFRA / "kubernetes" / f"{nome}.yaml").read_text(encoding="utf-8") for nome in COM_MANIFESTO}
        self.balde_existe = True
        if caminho and caminho.exists():
            guardado = json.loads(caminho.read_text(encoding="utf-8"))
            self.vigentes, self.balde_existe = guardado["vigentes"], guardado["balde_existe"]

    def trocar_manifesto(self, servico: str, manifesto: str) -> None:
        self.vigentes[servico] = manifesto
        self.guardar()

    def remover_balde(self) -> None:
        self.balde_existe = False
        self.guardar()

    def momento(self, servico: str) -> str:
        """Identifica o manifesto no ar. Uma leitura do cluster só vale para o manifesto que estava lá na hora."""
        return f"{servico} {selar(self.vigentes[servico])[:16]}"

    def guardar(self) -> None:
        if self.caminho:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            texto = json.dumps({"vigentes": self.vigentes, "balde_existe": self.balde_existe}, ensure_ascii=False, indent=1)
            self.caminho.write_text(texto, encoding="utf-8", newline="\n")
