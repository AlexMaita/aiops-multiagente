import atexit
import os
import shutil
import tempfile

# Antes de qualquer módulo do projeto: estas provas não usam o .env nem a pasta estado/ da pessoa.
os.environ["PASTA_DE_ESTADO"] = tempfile.mkdtemp(prefix="aiops-integracao-")
atexit.register(shutil.rmtree, os.environ["PASTA_DE_ESTADO"], ignore_errors=True)
os.environ["FERRAMENTAS_AO_VIVO"] = "1"
