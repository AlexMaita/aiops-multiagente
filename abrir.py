"""Porta de entrada. Na primeira vez cria o ambiente em .venv; depois só abre. Usa apenas a biblioteca padrão.

python abrir.py                    painel em http://127.0.0.1:4281
python abrir.py menu               menu no terminal: qualquer laboratório ou o painel
python abrir.py lab 4              roda um laboratório no terminal
python abrir.py testes             testes, sem rede
python abrir.py subir localstack   liga um serviço de container (ou k3s) e prepara o portal nele
python abrir.py descer localstack  desliga
python abrir.py gravar ...         grava de novo as respostas (veja nucleo/gravar.py)
"""

import hashlib
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import venv
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
AMBIENTE = RAIZ / ".venv"
PYTHON = AMBIENTE / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
LISTAS = [RAIZ / "requirements.txt", RAIZ / "travas.txt"]
MARCA = AMBIENTE / "instalado.txt"
CACHE = AMBIENTE / "baixados"


def preparar() -> None:
    if not (3, 10) <= sys.version_info[:2] <= (3, 13):
        sys.exit(f"O CrewAI pede Python de 3.10 a 3.13. Este é o {sys.version.split()[0]}.")
    selo = hashlib.sha256(b"".join(lista.read_bytes() for lista in LISTAS)).hexdigest()
    if MARCA.exists() and MARCA.read_text() == selo:
        return
    print("Primeira vez: criando o ambiente em .venv e baixando as dependências.")
    print("Leva de 2 a 10 minutos, conforme a internet e o disco. Nada é instalado fora desta pasta.", flush=True)
    if not PYTHON.exists():
        try:
            venv.create(AMBIENTE, with_pip=True)
        except subprocess.CalledProcessError:
            shutil.rmtree(AMBIENTE, ignore_errors=True)
            sys.exit("O Python não conseguiu criar o ambiente. No Debian e no Ubuntu, instale o pacote python3-venv e rode de novo.")
    comando = [str(PYTHON), "-m", "pip", "install", "--disable-pip-version-check", "-q", "--cache-dir", str(CACHE)]
    comando += ["-r", str(LISTAS[0]), "-c", str(LISTAS[1])]
    if subprocess.run(comando).returncode != 0:
        sys.exit("A instalação falhou. Confira a internet e rode de novo: ela continua de onde parou.")
    shutil.rmtree(CACHE, ignore_errors=True)
    MARCA.write_text(selo)


def rodar(*argumentos: str) -> int:
    ambiente = {**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": str(RAIZ)}
    try:
        return subprocess.run([str(PYTHON), *argumentos], cwd=RAIZ, env=ambiente).returncode
    except KeyboardInterrupt:
        return 0


def porta_da_tela() -> int:
    arquivo = RAIZ / ".env"
    linhas = arquivo.read_text(encoding="utf-8").splitlines() if arquivo.exists() else []
    do_arquivo = [linha.split("=", 1)[1].strip() for linha in linhas if linha.startswith("PORTA_DA_TELA=")]
    return int(os.environ.get("PORTA_DA_TELA") or (do_arquivo[-1] if do_arquivo and do_arquivo[-1] else 4281))


def responde(porta: int) -> bool:
    with socket.socket() as tomada:
        tomada.settimeout(0.5)
        return tomada.connect_ex(("127.0.0.1", porta)) == 0


def abrir_painel() -> int:
    porta = porta_da_tela()
    endereco = f"http://127.0.0.1:{porta}"
    if responde(porta):
        sys.exit(f"A porta {porta} já está em uso. Se for o painel, ele está em {endereco}. Se não, troque PORTA_DA_TELA no .env.")

    def avisar() -> None:
        for _ in range(240):
            if responde(porta):
                print(f"\nPainel em {endereco}. Ctrl+C encerra.", flush=True)
                if sys.stdout.isatty():
                    webbrowser.open(endereco)
                return
            time.sleep(0.5)

    threading.Thread(target=avisar, daemon=True).start()
    return rodar("-m", "streamlit", "run", "painel/app.py", "--server.port", str(porta), "--server.address", "127.0.0.1")


def principal(argumentos: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    comando, *resto = argumentos or ["painel"]
    if comando not in ("painel", "menu", "lab", "testes", "subir", "descer", "gravar"):
        print(__doc__)
        return 1
    preparar()
    if comando == "painel":
        return abrir_painel()
    if comando == "testes":
        return rodar("-m", "pytest", *resto)
    if comando == "gravar":
        return rodar("-m", "nucleo.gravar", *resto)
    codigo = rodar("-m", "nucleo.menu", comando, *resto)
    return abrir_painel() if codigo == 10 else codigo


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
