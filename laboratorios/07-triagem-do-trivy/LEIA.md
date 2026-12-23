# 7. Triagem do relatório do Trivy

O Trivy achou dezenas de falhas no inventário de pacotes da ouvidoria. O agente explica para a direção o que corrigir hoje e o que fica para a semana.

**Equipe:** Analista de vulnerabilidades, com `ler_relatorio_trivy`.

**Real:** o relatório é a saída do Trivy 0.77.0 sobre `dados/trivy/inventario-ouvidoria.cdx.json`, um inventário CycloneDX escrito para este projeto. Ele declara o pacote `xz-libs` 5.6.1-r0, a versão com o backdoor CVE-2024-3094. O pacote não foi baixado nem instalado.

**Para reparar:** o código junta as repetidas e ordena por gravidade e nota CVSS. O agente recebe só o topo da lista.

Rodar: `python abrir.py lab 7`. Saída gravada: [saida.md](saida.md).
