"""O painel ligado de verdade em uma porta livre: só o próprio computador consegue abrir a conexão que aprova pedidos."""

import socket
import subprocess
import sys
import time

import pytest

from nucleo.caminhos import RAIZ

FOLGA_S = 60


@pytest.fixture(scope="module")
def porta():
    with socket.socket() as tomada:
        tomada.bind(("127.0.0.1", 0))
        livre = tomada.getsockname()[1]
    comando = [sys.executable, "-m", "streamlit", "run", "painel/app.py", "--server.port", str(livre), "--server.address", "127.0.0.1"]
    servidor = subprocess.Popen(comando, cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        fim = time.monotonic() + FOLGA_S
        while time.monotonic() < fim and servidor.poll() is None:
            with socket.socket() as tomada:
                if tomada.connect_ex(("127.0.0.1", livre)) == 0:
                    break
            time.sleep(0.2)
        yield livre
    finally:
        servidor.terminate()
        servidor.wait(timeout=FOLGA_S)


def conectar(porta: int, host: str, origem: str) -> int:
    """Faz o pedido de WebSocket à mão, porque um cliente pronto não deixa mentir no Host. Devolve o código HTTP."""
    linhas = [
        "GET /_stcore/stream HTTP/1.1", f"Host: {host}:{porta}", f"Origin: http://{origem}:{porta}", "Connection: Upgrade", "Upgrade: websocket",
        "Sec-WebSocket-Version: 13", "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==", "", "",
    ]
    with socket.create_connection(("127.0.0.1", porta), timeout=FOLGA_S) as tomada:
        tomada.sendall("\r\n".join(linhas).encode())
        return int(tomada.recv(64).split()[1])


@pytest.mark.parametrize("nome", ["127.0.0.1", "localhost"])
def test_o_proprio_computador_conecta(porta, nome):
    assert conectar(porta, nome, nome) == 101


def test_pagina_de_outro_site_nao_conecta(porta):
    assert conectar(porta, "127.0.0.1", "outro-site.test") == 403


def test_dominio_estranho_apontado_para_ca_nao_conecta(porta):
    assert conectar(porta, "outro-site.test", "outro-site.test") == 403
