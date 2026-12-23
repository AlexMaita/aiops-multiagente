import os

import pytest

from nucleo.caminhos import CaminhoRecusado, caminho_de_saida, gravar_saida


@pytest.mark.parametrize("nome", [
    "", ".", "..", "../fora.tf", "..\\fora.tf", "/etc/passwd.tf", "C:\\fora.tf", "C:fora.tf", "sub/main.tf", ".env", ".tf", "a.tf:oculto.tf",
    "main.py", "main", "main.tf.exe", "con.tf", "NUL.json", "a\0.tf", "a" * 90 + ".tf",
])
def test_nome_perigoso_e_recusado(tmp_path, nome):
    with pytest.raises(CaminhoRecusado):
        gravar_saida(tmp_path / "saida", nome, "x")
    assert not list(tmp_path.rglob("*.*"))


def test_nome_simples_grava_dentro_da_pasta(tmp_path):
    destino = gravar_saida(tmp_path / "saida", "main.tf", "linha\n")
    assert destino.read_bytes() == b"linha\n"
    assert destino.parent == tmp_path / "saida"


def test_arquivo_grande_e_recusado(tmp_path):
    with pytest.raises(CaminhoRecusado, match="grande demais"):
        gravar_saida(tmp_path, "main.tf", "a" * 64_001)


def test_atalho_para_fora_e_recusado(tmp_path):
    fora = tmp_path / "segredo.tf"
    fora.write_text("não mexer")
    pasta = tmp_path / "saida"
    pasta.mkdir()
    try:
        os.symlink(fora, pasta / "main.tf")
    except OSError:
        pytest.skip("este Windows não deixa criar atalho sem permissão de administrador")
    with pytest.raises(CaminhoRecusado):
        caminho_de_saida(pasta, "main.tf")
