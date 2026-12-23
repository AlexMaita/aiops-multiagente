"""Desliga o que o CrewAI manda para fora e prende à pasta estado/ o que ele grava. Importe antes de qualquer `crewai`."""

import os

from nucleo.caminhos import ESTADO

PASTA = ESTADO / "crewai"

os.environ.update({
    "CREWAI_DISABLE_TELEMETRY": "true",
    "CREWAI_DISABLE_TRACKING": "true",
    "CREWAI_DISABLE_VERSION_CHECK": "true",
    "CREWAI_TRACING_ENABLED": "false",
    "OTEL_SDK_DISABLED": "true",
    "CREWAI_STORAGE_DIR": str(PASTA),
})

import crewai_core.settings  # noqa: E402
import crewai_core.token_manager  # noqa: E402

# Não há variável de ambiente para este: sem a troca, o CrewAI testa a escrita em ~/.config/crewai ao ser importado.
crewai_core.settings.DEFAULT_CONFIG_PATH = PASTA / "settings.json"


def _credenciais():
    pasta = PASTA / "credenciais"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


# Mesma razão: ao rodar uma equipe, ele cria uma chave na pasta de dados da pessoa e procura ali uma conta do serviço pago.
crewai_core.token_manager.TokenManager._get_secure_storage_path = staticmethod(_credenciais)
