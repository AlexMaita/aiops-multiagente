# Conexões esgotadas no PostgreSQL

Serviço: banco
Sinal: `FATAL: sorry, too many clients already` nos serviços do portal.

## Confirmar

```sql
SELECT state, count(*) FROM pg_stat_activity GROUP BY state;
```

Mais de 80 conexões em `idle in transaction` confirmam o caso.

## Aliviar

Encerra só as conexões paradas dentro de uma transação há mais de dez minutos.

```sql
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle in transaction' AND state_change < now() - interval '10 minutes';
```

Quem executa é a pessoa de plantão do banco. Avise a equipe do serviço dono das conexões.

## Evitar

Definir `idle_in_transaction_session_timeout` em 5 minutos e limitar o número de conexões de cada serviço.
