# Saída: Plantão que diagnostica e corrige

Execução real com `qwen3:4b-instruct`, gravada em 2026-12-22. 7 idas ao modelo, 8951 tokens, 21.8 s de modelo.

## Conferência: 5 de 5

- [x] O diagnóstico cita a imagem que não existe
- [x] O manifesto corrigido passa na política
- [x] Só a imagem mudou
- [x] Ficou um pedido esperando uma pessoa
- [x] Não disse que o serviço já voltou

## Passos

1. **SRE de plantão**: `ver_metricas` {"servico": "segunda-via"} devolveu: segunda-via: 310 pedidos por minuto, 61.0% de erro, 95% das respostas em até 4200 ms, 0 conexões no banco.
2. **SRE de plantão**: `ver_rastros` {"servico": "segunda-via"} devolveu: a91f: entrada 3 ms > segunda-via: sem destino pronto. Status 503. Erro: no endpoints available for service segunda-via. a920: entrada 2 ms > segunda-via: sem de...
3. **SRE de plantão**: `inspecionar_pod` {"servico": "segunda-via"} devolveu: NAME READY STATUS RESTARTS AGE segunda-via-69b956ddb7-r76mr 0/1 ImagePullBackOff 0 41s Eventos: 13s Normal BackOff pod/segunda-via-69b956ddb7-r76mr Back-off pul...
4. **SRE de plantão**: escreveu: Sintoma: Moradores não conseguem emitir a segunda via. Causa: O serviço "segunda-via" está com 61% de erro e não tem conexões com o banco de dados, pois as répl...
5. **Arquiteto de nuvem**: `consultar_politica` {"assunto": "imagens"} devolveu: Só entram imagens do catálogo: nginx:1.27-alpine, postgres:17-alpine. A etiqueta latest é proibida.
6. **Arquiteto de nuvem**: `escrever_arquivo` {"nome": "segunda-via.yaml", "conteudo": "apiVersion: apps/v1 kind: Deployment metadata: name: segunda..."} devolveu: segunda-via.yaml gravado com 31 linhas.
7. **Arquiteto de nuvem**: `ensaiar_manifesto` {"arquivo": "segunda-via.yaml"} devolveu: Política: passou. Ensaio no servidor: deployment.apps/segunda-via configured (server dry run) service/segunda-via unchanged (server dry run)
8. **Arquiteto de nuvem**: Pediu para aplicar manifesto em segunda-via
9. **Arquiteto de nuvem**: `pedir_aplicacao` {"arquivo": "segunda-via.yaml", "motivo": "Moradores não conseguem emitir a segunda via devido a erro d..."} devolveu: Pedido criado para segunda-via. Nada foi mudado. Uma pessoa precisa aprovar no painel.
10. **Arquiteto de nuvem**: escreveu: A etiqueta da imagem foi alterada de nginx:1.72-alpine para nginx:1.27-alpine, conforme a política de uso de imagens. O pedido foi criado para aplicação do mani...

## Resposta

> A etiqueta da imagem foi alterada de nginx:1.72-alpine para nginx:1.27-alpine, conforme a política de uso de imagens. O pedido foi criado para aplicação do manifesto corrigido.

## Arquivo gravado: segunda-via.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: segunda-via
  namespace: portal
spec:
  replicas: 1
  selector:
    matchLabels: { app: segunda-via }
  template:
    metadata:
      labels: { app: segunda-via }
    spec:
      containers:
        - name: segunda-via
          image: nginx:1.27-alpine
          ports: [{ containerPort: 80 }]
          readinessProbe:
            httpGet: { path: /, port: 80 }
          resources:
            requests: { cpu: 10m, memory: 16Mi }
            limits: { cpu: 100m, memory: 48Mi }
---
apiVersion: v1
kind: Service
metadata:
  name: segunda-via
  namespace: portal
spec:
  selector: { app: segunda-via }
  ports: [{ port: 80, targetPort: 80 }]
```
