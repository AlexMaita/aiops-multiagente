# 10. Procedimento e registro do ocorrido

O banco recusou conexões por 19 minutos. O agente acha o procedimento escrito, copia o comando certo e registra o ocorrido.

**Equipe:** SRE de procedimentos, com `ler_procedimento` e `escrever_arquivo`.

**Real:** o registro em Markdown, conferido contra o texto do procedimento.

**Para reparar:** o SQL do registro tem de ser igual ao do procedimento, letra por letra. O agente não executa nada no banco e não tem ferramenta para isso.

Rodar: `python abrir.py lab 10`. Saída gravada: [saida.md](saida.md).
