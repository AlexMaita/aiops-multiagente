# Saída: Observabilidade preditiva

Execução real com `qwen3:4b-instruct`, gravada em 2026-12-22. 5 idas ao modelo, 4492 tokens, 18.2 s de modelo.

## Conferência: 3 de 6

- [x] O promtool aceitou a regra
- [ ] O alerta divide duas taxas e compara com 5%
- [ ] O alerta filtra a segunda via e os status 5xx
- [ ] Só usou métricas do catálogo
- [x] O painel tem os dois gráficos
- [x] Os dias da resposta são os calculados

## Passos

1. **Analista de observabilidade**: `listar_metricas`  devolveu: http_requests_total: contador de pedidos, com os rótulos servico e status http_request_duration_seconds_bucket: histograma de duração dos pedidos, com o rótulo...
2. **Analista de observabilidade**: `gravar_alerta` {"nome": "SegundaViaComErro", "expressao_promql": "http_requests_total{servico=\"segunda_via\", status=\"5xx\"} / h...", "minutos": "10"} devolveu: Regra aceita pelo promtool. Checking /trabalho/regras.yml SUCCESS: 1 rules found
3. **Analista de observabilidade**: escreveu: A expressão PromQL gravada é: `http_requests_total{servico="segunda_via", status="5xx"} / http_requests_total{servico="segunda_via"} > 0.05`. A resposta do prom...
4. **Analista de observabilidade**: `prever_disco_cheio`  devolveu: Uso atual: 78.5% de 200 GB. Crescimento: 1.99 GB por dia. Chega a 90% em 11 dias e enche em 21 dias.
5. **Analista de observabilidade**: `gravar_painel_grafana` {"titulo": "Portal do Cidadão", "expressoes": "['sum by (servico) (http_requests_total{status=~\"200|204\"})..."} devolveu: painel.json gravado com 2 gráficos.
6. **Analista de observabilidade**: escreveu: O disco do banco chega a 90% em 11 dias e enche em 21 dias. O painel foi gravado com sucesso.

## Resposta

> O disco do banco chega a 90% em 11 dias e enche em 21 dias. O painel foi gravado com sucesso.

## Arquivo gravado: painel.json

```json
{
  "title": "Portal do Cidadão",
  "schemaVersion": 41,
  "refresh": "30s",
  "time": {
    "from": "now-6h",
    "to": "now"
  },
  "panels": [
    {
      "id": 1,
      "type": "timeseries",
      "title": "sum by (servico) (http_requests_total{status=~\"200|204\"}) / ",
      "gridPos": {
        "h": 8,
        "w": 12,
        "x": 0,
        "y": 0
      },
      "datasource": {
        "type": "prometheus",
        "uid": "${DS_PROMETHEUS}"
      },
      "targets": [
        {
          "refId": "A",
          "expr": "sum by (servico) (http_requests_total{status=~\"200|204\"}) / sum by (servico) (http_requests_total{servico=\"segunda_via\"})"
        }
      ]
    },
    {
      "id": 2,
      "type": "timeseries",
      "title": "sum by (mount) (node_filesystem_size{mount=~\"/var/lib/postgr",
      "gridPos": {
        "h": 8,
        "w": 12,
        "x": 12,
        "y": 0
      },
      "datasource": {
        "type": "prometheus",
        "uid": "${DS_PROMETHEUS}"
      },
      "targets": [
        {
          "refId": "A",
          "expr": "sum by (mount) (node_filesystem_size{mount=~\"/var/lib/postgresql|/var/lib/mysql\"}) - sum by (mount) (node_filesystem_used{mount=~\"/var/lib/postgresql|/var/lib/mysql\"})"
        }
      ]
    }
  ]
}
```

## Arquivo gravado: regras.yml

```yml
groups:
- name: portal
  rules:
  - alert: SegundaViaComErro
    expr: http_requests_total{servico="segunda_via", status="5xx"} / http_requests_total{servico="segunda_via"}
      > 0.05
    for: 10m
    labels:
      gravidade: alta
```
