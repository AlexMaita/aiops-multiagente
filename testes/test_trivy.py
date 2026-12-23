import json

import pytest

from ferramentas.leitura import ler_json
from nucleo.caminhos import DADOS
from nucleo.trivy import RelatorioInvalido, contar, ler_relatorio

RELATORIO = ler_json("trivy/relatorio-ouvidoria.json")


def falha(codigo, gravidade="HIGH", pacote="curl", corrigida="2", nota=None):
    item = {"VulnerabilityID": codigo, "Severity": gravidade, "PkgName": pacote, "InstalledVersion": "1", "FixedVersion": corrigida, "Title": codigo}
    return {**item, "CVSS": {"nvd": {"V3Score": nota}}} if nota else item


def relatorio(*falhas):
    return {"Results": [{"Vulnerabilities": list(falhas)}]}


def test_relatorio_real_comeca_pelo_backdoor_da_biblioteca_de_compressao():
    primeira = ler_relatorio(RELATORIO)[0]
    assert (primeira["id"], primeira["pacotes"], primeira["instalada"], primeira["gravidade"]) == ("CVE-2024-3094", ["xz-libs"], "5.6.1-r0", "CRITICAL")
    assert primeira["corrigida"]


def test_relatorio_e_do_inventario_do_repositorio():
    inventario = json.loads((DADOS / "trivy" / "inventario-ouvidoria.cdx.json").read_text(encoding="utf-8"))
    declarados = {(c["name"], c["version"]) for c in inventario["components"]}
    achados = {(v["PkgName"], v["InstalledVersion"]) for r in RELATORIO["Results"] for v in r.get("Vulnerabilities") or []}
    assert RELATORIO["ArtifactType"] == "cyclonedx"
    assert achados <= declarados


def test_mesma_falha_em_dois_pacotes_conta_uma_vez():
    [unica] = ler_relatorio(relatorio(falha("CVE-1", pacote="libssl3"), falha("CVE-1", pacote="libcrypto3")))
    assert sorted(unica["pacotes"]) == ["libcrypto3", "libssl3"]


def test_ordem_e_gravidade_nota_e_correcao_disponivel():
    lidas = ler_relatorio(relatorio(
        falha("CVE-5", "LOW", nota=9.9), falha("CVE-4", "HIGH", corrigida=""), falha("CVE-3", "HIGH"), falha("CVE-2", "HIGH", nota=8.1), falha("CVE-1", "CRITICAL"),
    ))
    assert [f["id"] for f in lidas] == ["CVE-1", "CVE-2", "CVE-3", "CVE-4", "CVE-5"]


def test_relatorio_sem_falhas_ou_com_gravidade_estranha():
    assert ler_relatorio({"Results": [{"Target": "x"}, {"Vulnerabilities": None}]}) == []
    with pytest.raises(RelatorioInvalido, match="Results"):
        ler_relatorio({"matches": []})
    estranha = ler_relatorio(relatorio(falha("CVE-1", "ESTRANHA"), falha("CVE-2", "LOW")))
    assert [f["id"] for f in estranha] == ["CVE-2", "CVE-1"]
    assert sum(contar(estranha).values()) == 2
