# PostgreSQL locking mental model

- MVCC controls row-version visibility; isolation controls concurrency guarantees.
- Ordinary SELECT does not acquire a row lock that blocks ordinary updates.
- UPDATE and DELETE implicitly acquire conflicting row locks, generally held until transaction end. RETURNING only returns modified values.
- SELECT FOR UPDATE acquires a row lock before application-side calculation; use the same transaction for read and write.
- Under READ COMMITTED, an atomic relative UPDATE can wait for a concurrent updater and re-evaluate against the updated row. Absolute assignments computed from stale reads can lose updates (see evidence/09-lost-update.md).
- Optimistic locking uses conditional UPDATE with an explicit version or short-lived PostgreSQL xmin token. UPDATE still acquires locks internally. xmin is not a durable monotonic business version; xmax is unsuitable as a version token.
- SERIALIZABLE uses SSI dependency tracking; retry entire transactions on 40001 and re-evaluate business invariants.

## Production choices
Simple arithmetic: atomic conditional UPDATE. Complex read-modify-write: optimistic CAS or SELECT FOR UPDATE. Cross-row invariants: SERIALIZABLE or appropriate explicit coordination. Keep transactions short; avoid external network calls while holding locks.

## Observability lab
While B waits on A's uncommitted UPDATE, use a third session to query pg_stat_activity and pg_blocking_pids(pid). A transactionid lock wait is a common representation of row-update contention. This is a predicted observation, not yet validated. No wait latency measured.