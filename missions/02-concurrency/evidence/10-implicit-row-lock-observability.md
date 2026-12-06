# Implicit row locking: actual observation

Terminal A began READ COMMITTED and executed UPDATE mvcc_accounts SET balance = balance - 2000 WHERE account_id = 1001; UPDATE 1, transaction remained open. Terminal B began READ COMMITTED and attempted relative UPDATE subtracting 3000, with no completion shown.

Terminal C PostgreSQL 17.11 queried pg_stat_activity with pg_blocking_pids(pid). Actual output:

```text
pid | state               | wait_event_type | wait_event    | blocked_by
721 | idle in transaction | Client          | ClientRead    | {}
769 | active              | Lock            | transactionid | {721}
```

This validates implicit conflicting row locking without SELECT FOR UPDATE or RETURNING. PID 721 holds an open transaction and waits for client input; PID 769 waits for transaction completion. Active does not necessarily mean CPU execution. Inspect wait events and blockers together.

Limitations: initial reset to 10000 was not shown in this transcript; final balance and successful completion of both transactions are pending. No lock wait duration measured.
