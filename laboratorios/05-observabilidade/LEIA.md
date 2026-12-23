# 5. Observabilidade preditiva

Uma frase da equipe vira um alerta em PromQL. A tendência do disco do banco vira uma data, e as duas viram um painel do Grafana.

**Equipe:** Analista de observabilidade, com `listar_metricas`, `prever_disco_cheio`, `gravar_alerta` e `gravar_painel_grafana`.

**Real:** o `promtool` confere a regra de alerta. A previsão é uma reta por mínimos quadrados, em `nucleo/contas.py`.

**Simulado:** os 14 dias de uso do disco e o catálogo de métricas. O painel do Grafana é gerado, mas não foi aberto em um Grafana.

**Para reparar:** regra aceita pelo `promtool` tem sintaxe certa, e isso não garante que a conta faça sentido. Por isso há uma conferência separada para a expressão.

Rodar: `python abrir.py lab 5`. Saída gravada: [saida.md](saida.md).
