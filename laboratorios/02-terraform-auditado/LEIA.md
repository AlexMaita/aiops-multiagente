# 2. Terraform escrito e auditado

Um agente escreve o Terraform do balde de anexos. Outro, que não pode escrever, audita com três ferramentas e dá o veredito.

**Equipe:** Arquiteto de nuvem, com `consultar_politica` e `escrever_arquivo`. Auditor de infraestrutura, com `avaliar_politica`, `rodar_checkov` e `planejar_terraform`.

**Real:** o Checkov roda sobre o arquivo do agente, e `terraform validate` e `terraform plan` rodam contra o LocalStack.

**Para reparar:** quem audita não tem ferramenta de escrita. A lista de ferramentas de cada papel está em `nucleo/agentes.py`, e a fábrica recusa qualquer uma fora dela.

Rodar: `python abrir.py lab 2`. Saída gravada: [saida.md](saida.md).
