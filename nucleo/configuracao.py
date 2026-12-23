"""Tudo o que muda por variável de ambiente, lido uma vez só do .env."""

import os

from dotenv import load_dotenv

from nucleo.caminhos import RAIZ

load_dotenv(RAIZ / ".env")

LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "").rstrip("/")
LLM_MODEL = os.environ.get("LLM_MODEL") or "qwen3:4b-instruct"
LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
FERRAMENTAS_AO_VIVO = os.environ.get("FERRAMENTAS_AO_VIVO") == "1"
PORTA_DA_TELA = int(os.environ.get("PORTA_DA_TELA") or 4281)
LOCALSTACK_URL = "http://127.0.0.1:4286"
