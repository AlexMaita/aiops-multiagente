# 4. Plantão que diagnostica e corrige

Ninguém consegue emitir a segunda via. Um agente junta métricas, rastros e a situação das réplicas para achar a causa. O outro recebe o diagnóstico e escreve a correção.

**Equipe:** SRE de plantão, só com ferramentas de leitura. Arquiteto de nuvem, com `escrever_arquivo`, `ensaiar_manifesto` e `pedir_aplicacao`.

**Real:** o serviço está quebrado de verdade no k3s, com a imagem `nginx:1.72-alpine`, que não existe. Os eventos lidos são os do cluster.

**Simulado:** métricas e rastros.

**Para reparar:** cada ida ao modelo é um ciclo de pensar, usar uma ferramenta e ler o resultado (ReAct). Se o ensaio recusa o arquivo, o texto da recusa volta para o agente corrigir.

Rodar: `python abrir.py lab 4`. Saída gravada: [saida.md](saida.md).
