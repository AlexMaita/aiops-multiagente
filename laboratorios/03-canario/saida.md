# Saída: Canário com decisão por limiar

Execução real com `qwen3:4b-instruct`, gravada em 2026-12-22. 7 idas ao modelo, 6882 tokens, 8.7 s de modelo.

## Conferência: 4 de 4

- [x] O manifesto passa na política
- [x] O servidor do Kubernetes aceitou no ensaio
- [x] Ficou um pedido esperando uma pessoa
- [x] A decisão é reverter, com 8,1% de erro

## Passos

1. **SRE de Kubernetes**: `consultar_politica` {"assunto": "imagens"} devolveu: Só entram imagens do catálogo: nginx:1.27-alpine, postgres:17-alpine. A etiqueta latest é proibida.
2. **SRE de Kubernetes**: `consultar_politica` {"assunto": "manifesto"} devolveu: Só Deployment e Service, no namespace portal, com readinessProbe e limites de cpu e memória, sem privilégio.
3. **SRE de Kubernetes**: `escrever_arquivo` {"nome": "agendamento-canario.yaml", "conteudo": "apiVersion: apps/v1 kind: Deployment metadata: name: agendam..."} devolveu: agendamento-canario.yaml gravado com 45 linhas.
4. **SRE de Kubernetes**: `ensaiar_manifesto` {"arquivo": "agendamento-canario.yaml"} devolveu: Política: passou. Ensaio no servidor: deployment.apps/agendamento-canario created (server dry run) service/agendamento-canario created (server dry run)
5. **SRE de Kubernetes**: Pediu para aplicar manifesto em agendamento-canario
6. **SRE de Kubernetes**: `pedir_aplicacao` {"arquivo": "agendamento-canario.yaml", "motivo": "Teste de canário para o serviço de agendamento."} devolveu: Pedido criado para agendamento-canario. Nada foi mudado. Uma pessoa precisa aprovar no painel.
7. **SRE de Kubernetes**: escreveu: O ensaio passou com sucesso. O pedido foi criado para o canário do serviço de agendamento.
8. **SRE de Kubernetes**: `medir_canario` {"servico": "agendamento"} devolveu: Canário: 34 erros em 420 pedidos (8.1%). Estável: 0.4%. Decisão da regra: reverter, acima de 5% de erro.
9. **SRE de Kubernetes**: escreveu: Decisão: reverter, 8.1% vs 0.4%.

## Resposta

> Decisão: reverter, 8.1% vs 0.4%.

## Arquivo gravado: agendamento-canario.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agendamento-canario
  namespace: portal
spec:
  replicas: 1
  selector:
    matchLabels:
      app: agendamento-canario
  template:
    metadata:
      labels:
        app: agendamento-canario
    spec:
      containers:
      - name: agendamento-canario
        image: nginx:1.27-alpine
        ports:
        - containerPort: 80
        readinessProbe:
          httpGet:
            path: /
            port: 80
        resources:
          limits:
            cpu: 100m
            memory: 48Mi
          requests:
            cpu: 100m
            memory: 48Mi
---
apiVersion: v1
kind: Service
metadata:
  name: agendamento-canario
  namespace: portal
spec:
  selector:
    app: agendamento-canario
  ports:
    - protocol: TCP
      port: 80
      targetPort: 80
  type: ClusterIP
```
