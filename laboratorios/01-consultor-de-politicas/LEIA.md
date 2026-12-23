# 1. Consultor de políticas

Um agente planeja um balde de armazenamento para a ouvidoria. Antes de decidir o nome, a região e a privacidade, ele consulta as regras da casa por uma ferramenta de leitura.

**Equipe:** Arquiteto de nuvem, com `consultar_politica`.

**Real:** as regras são as mesmas que o código usa para barrar arquivos. O plano sai em JSON e o código confere campo por campo.

**Para reparar:** a política é consultada por assunto. Se o agente pula um assunto, a conferência mostra.

Rodar: `python abrir.py lab 1`. Saída gravada: [saida.md](saida.md).
