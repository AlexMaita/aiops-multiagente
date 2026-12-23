import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

# Antes de qualquer módulo do projeto: os testes não leem o .env da pessoa nem escrevem na pasta estado/ dela.
os.environ["PASTA_DE_ESTADO"] = tempfile.mkdtemp(prefix="aiops-testes-")
atexit.register(shutil.rmtree, os.environ["PASTA_DE_ESTADO"], ignore_errors=True)
for nome in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY", "FERRAMENTAS_AO_VIVO"):
    os.environ[nome] = ""
sys.path.insert(0, str(Path(__file__).parent))

import pytest  # noqa: E402

from apoio import ContainersFalsos, ModeloFalso  # noqa: E402
from nucleo.sala import Sala  # noqa: E402


@pytest.fixture
def sala(tmp_path):
    return Sala("teste", tmp_path, ContainersFalsos(), modelo=ModeloFalso())
