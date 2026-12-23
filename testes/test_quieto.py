"""Rodar uma equipe não pode deixar nada na pasta da pessoa. O CrewAI, sozinho, deixa."""

import os
import subprocess
import sys

from nucleo.caminhos import RAIZ

FOLGA_S = 180


def test_nada_e_escrito_fora_do_projeto(tmp_path):
    casa, estado = tmp_path / "casa", tmp_path / "estado"
    (casa / "AppData" / "Local").mkdir(parents=True)
    (casa / "AppData" / "Roaming").mkdir()
    antes = sorted(casa.rglob("*"))
    ambiente = {nome: valor for nome, valor in os.environ.items() if not nome.startswith("XDG_")}
    ambiente |= {"HOME": str(casa), "USERPROFILE": str(casa), "LOCALAPPDATA": str(casa / "AppData" / "Local"), "APPDATA": str(casa / "AppData" / "Roaming")}
    ambiente |= {"PASTA_DE_ESTADO": str(estado), "PYTHONUTF8": "1"}
    feito = subprocess.run([sys.executable, "-m", "nucleo.menu", "lab", "1"], cwd=RAIZ, env=ambiente, capture_output=True, text=True, encoding="utf-8", timeout=FOLGA_S)
    assert feito.returncode == 0, feito.stderr[-2000:]
    assert sorted(casa.rglob("*")) == antes
    assert (estado / "auditoria.jsonl").exists()
