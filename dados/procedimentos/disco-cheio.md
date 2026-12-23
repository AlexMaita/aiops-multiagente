# Disco do banco perto do limite

Serviço: banco
Sinal: menos de 15% livres em `/var/lib/postgresql`.

## Confirmar

```sql
SELECT pg_size_pretty(pg_database_size(current_database()));
```

## Aliviar

Aumentar o volume. Nunca apagar arquivo de `pg_wal` à mão.

## Evitar

Alerta de previsão com sete dias de antecedência.
