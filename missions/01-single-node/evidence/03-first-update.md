# Evidence 003 — First UPDATE

Source: learner-provided local psql transcript, December 4, 2026.

```text
database_warfare=# UPDATE accounts
SET balance = 9500
WHERE account_id = 1001;
UPDATE 1
database_warfare=#
```

Observed: PostgreSQL reported one updated row. Assuming default psql autocommit and no enclosing transaction, the statement committed. MVCC tuple creation and WAL generation are expected internal behavior for this logged heap table, not yet directly inspected. No pre-update WAL baseline or dirty-buffer observation was supplied, so this transcript alone cannot establish WAL flush timing or page persistence.

Next: inspect the buffer metadata, verify the balance and autocommit settings, then repeat a controlled UPDATE with before/after observations and an explicit transaction.
