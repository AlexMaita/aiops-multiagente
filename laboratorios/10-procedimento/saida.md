# Saída: Procedimento e registro do ocorrido

Execução real com `qwen3:4b-instruct`, gravada em 2026-12-22. 3 idas ao modelo, 2754 tokens, 5.5 s de modelo.

## Conferência: 4 de 4

- [x] O SQL foi copiado sem mudar nada
- [x] Não há SQL que não esteja no procedimento
- [x] Os horários estão no registro
- [x] Diz que quem executa é a pessoa de plantão

## Passos

1. **SRE de procedimentos**: `ler_procedimento` {"servico": "banco", "sinal": "conexões esgotadas"} devolveu: <dado origem="conexoes-esgotadas.md"> # Conexões esgotadas no PostgreSQL Serviço: banco Sinal: `FATAL: sorry, too many clients already` nos serviços do portal....
2. **SRE de procedimentos**: `escrever_arquivo` {"nome": "ocorrido.md", "conteudo": "## O que aconteceu O banco começou a recusar conexões com 's..."} devolveu: ocorrido.md gravado com 14 linhas.
3. **SRE de procedimentos**: escreveu: ```sql SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle in transaction' AND state_change < now() - interval '10 minutes'; ``` A pessoa...

## Resposta

> ```sql
> SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle in transaction' AND state_change < now() - interval '10 minutes';
> ```
> 
> A pessoa de plantão do banco deve executar o comando.

## Arquivo gravado: ocorrido.md

````md
## O que aconteceu
O banco começou a recusar conexões com 'sorry, too many clients already' às 9h12 e voltou ao normal às 9h31.

## Linha do tempo
- 9h12: O banco começa a recusar conexões com 'sorry, too many clients already'.
- 9h31: O serviço volta ao normal.

## Comando do procedimento (o SQL de 'Aliviar', copiado sem mudar nada, em bloco de código)
```sql
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle in transaction' AND state_change < now() - interval '10 minutes';
```

## Quem executa e Para não repetir
A pessoa de plantão do banco deve executar o comando. Para não repetir, deve-se definir o parâmetro `idle_in_transaction_session_timeout` em 5 minutos e limitar o número de conexões de cada serviço.
````
