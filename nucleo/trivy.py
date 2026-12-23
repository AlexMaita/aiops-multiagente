"""Leitura do relatório do Trivy e a ordem em que as falhas devem ser tratadas."""

GRAVIDADES = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"]


class RelatorioInvalido(ValueError):
    pass


def ler_relatorio(relatorio: dict) -> list[dict]:
    """Uma linha por falha, já em ordem. O mesmo CVE em dois pacotes da mesma origem vira uma linha só."""
    if not isinstance(relatorio, dict) or "Results" not in relatorio:
        raise RelatorioInvalido("O arquivo não parece um relatório JSON do Trivy: falta o campo Results.")
    falhas: dict[str, dict] = {}
    for resultado in relatorio["Results"] or []:
        for item in resultado.get("Vulnerabilities") or []:
            falha = falhas.setdefault(item["VulnerabilityID"], {
                "id": item["VulnerabilityID"],
                "gravidade": item["Severity"] if item.get("Severity") in GRAVIDADES else "UNKNOWN",
                "nota": max((fonte.get("V3Score", 0) for fonte in (item.get("CVSS") or {}).values()), default=0),
                "pacotes": [],
                "instalada": item.get("InstalledVersion", ""),
                "corrigida": item.get("FixedVersion", ""),
                "titulo": item.get("Title") or (item.get("Description") or "")[:120],
            })
            if item["PkgName"] not in falha["pacotes"]:
                falha["pacotes"].append(item["PkgName"])
    return sorted(falhas.values(), key=_ordem)


def _ordem(falha: dict) -> tuple:
    # Mesma gravidade: maior nota CVSS primeiro, depois a que já tem correção, porque dá para agir hoje.
    return GRAVIDADES.index(falha["gravidade"]), -falha["nota"], not falha["corrigida"], falha["id"]


def contar(falhas: list[dict]) -> dict[str, int]:
    total = {gravidade: sum(f["gravidade"] == gravidade for f in falhas) for gravidade in GRAVIDADES}
    return {gravidade: quantas for gravidade, quantas in total.items() if quantas}
