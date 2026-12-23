# 3. Canário com decisão por limiar

Uma versão nova do agendamento vai primeiro para poucos moradores. O agente escreve o manifesto, ensaia no servidor e pede a aplicação. Depois outro agente lê as medidas e diz se promove ou reverte.

**Equipe:** SRE de Kubernetes, duas vezes: uma para publicar, outra só com `medir_canario`.

**Real:** o ensaio é um `kubectl apply --dry-run=server` no k3s, com uma conta que não pode apagar nada.

**Simulado:** as medidas do canário, 34 erros em 420 pedidos.

**Para reparar:** a regra de 5% está em `nucleo/contas.py`. O modelo repete a decisão, não a toma.

Rodar: `python abrir.py lab 3`. Saída gravada: [saida.md](saida.md).
