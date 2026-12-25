# Mission 9.1 — Two-phase commit (2PC)

**Completed hands-on, 25 December 2026 — PostgreSQL 17, Docker Compose, Windows PowerShell.**

## Problem and design

A debit and credit across independent database instances cannot be made atomic by a single local transaction. In classical 2PC a coordinator asks all participants to durably prepare; if all vote YES, it may durably decide COMMIT, otherwise it can decide ABORT. Participants resolve their prepared transactions according to that decision. This is unanimous preparation, not majority quorum. 2PC does not itself provide globally simultaneous visibility or distributed isolation.

```text
                           Coordinator
                        /              \
Phase 1            PREPARE A         PREPARE B
                    YES / NO         YES / NO
                        \              /
                  Durable global decision
                        /              \
Phase 2            COMMIT/ABORT     COMMIT/ABORT
```

The learner acted as the manual coordinator. A crash-safe coordinator, durable decision log, participant crash/restart and consensus-backed failover were discussed, **not implemented or tested**.

## Setup

Create compose.yaml in this directory (lab-only credentials, no exposed ports):

```yaml
name: warfare-2pc
services:
  bank-a:
    image: postgres:17
    environment:
      POSTGRES_PASSWORD: labpassword
      POSTGRES_DB: banking
    command: [postgres, -c, max_prepared_transactions=10]
    volumes:
      - bank-a-data:/var/lib/postgresql/data
  bank-b:
    image: postgres:17
    environment:
      POSTGRES_PASSWORD: labpassword
      POSTGRES_DB: banking
    command: [postgres, -c, max_prepared_transactions=10]
    volumes:
      - bank-b-data:/var/lib/postgresql/data
volumes:
  bank-a-data:
  bank-b-data:
```

Run `docker compose up -d` and verify both with `pg_isready`. Initialize once on fresh volumes:

```powershell
docker compose exec -T bank-a psql -U postgres -d banking -v ON_ERROR_STOP=1 -c "CREATE TABLE accounts (id INT PRIMARY KEY, balance INT NOT NULL CHECK (balance >= 0)); INSERT INTO accounts VALUES (1,5000);"
docker compose exec -T bank-b psql -U postgres -d banking -v ON_ERROR_STOP=1 -c "CREATE TABLE accounts (id INT PRIMARY KEY, balance INT NOT NULL CHECK (balance >= 0)); INSERT INTO accounts VALUES (2,2000);"
```

## Experiment 1 — Commit

```powershell
docker compose exec -T bank-a psql -U postgres -d banking -v ON_ERROR_STOP=1 -c "BEGIN; UPDATE accounts SET balance = balance - 1000 WHERE id=1; PREPARE TRANSACTION 'transfer_001';"
docker compose exec -T bank-b psql -U postgres -d banking -v ON_ERROR_STOP=1 -c "BEGIN; UPDATE accounts SET balance = balance + 1000 WHERE id=2; PREPARE TRANSACTION 'transfer_001';"
docker compose exec -T bank-a psql -U postgres -d banking -c "SELECT * FROM pg_prepared_xacts; SELECT * FROM accounts;"
docker compose exec -T bank-b psql -U postgres -d banking -c "SELECT * FROM pg_prepared_xacts; SELECT * FROM accounts;"
docker compose exec -T bank-a psql -U postgres -d banking -c "COMMIT PREPARED 'transfer_001';"
docker compose exec -T bank-b psql -U postgres -d banking -c "COMMIT PREPARED 'transfer_001';"
```

Observed outputs (transcribed):

| Stage | A balance | B balance | Prepared state |
|---|---:|---:|---|
| Before | 5000 | 2000 | None |
| Prepared | 5000 | 2000 | A local XID 743; B local XID 746; common GID transfer_001 |
| Both committed | 4000 | 3000 | Zero rows on both |

Committed total remains 7000. A and B can expose different stages while commits are delivered separately; no global snapshot was tested.

## Experiment 2 — Participant rejects debit

```powershell
docker compose exec -T bank-a psql -U postgres -d banking -v ON_ERROR_STOP=1 -c "BEGIN; UPDATE accounts SET balance = balance + 5000 WHERE id=1; PREPARE TRANSACTION 'transfer_002';"
docker compose exec -T bank-b psql -U postgres -d banking -v ON_ERROR_STOP=1 -c "BEGIN; UPDATE accounts SET balance = balance - 5000 WHERE id=2; PREPARE TRANSACTION 'transfer_002';"
docker compose exec -T bank-a psql -U postgres -d banking -c "ROLLBACK PREPARED 'transfer_002';"
```

Observed Bank B:
```text
ERROR: new row for relation "accounts" violates check constraint "accounts_balance_check"
DETAIL: Failing row contains (2, -2000).
```
After rollback, balances remained 4000 and 3000; both prepared transaction views had zero rows.

## Experiment 3 — Simulated coordinator unavailability

Prepare a new transfer and withhold the final decision (manual coordinator simulation):

```powershell
docker compose exec -T bank-a psql -U postgres -d banking -c "BEGIN; UPDATE accounts SET balance = balance - 500 WHERE id=1; PREPARE TRANSACTION 'transfer_003';"
docker compose exec -T bank-b psql -U postgres -d banking -c "BEGIN; UPDATE accounts SET balance = balance + 500 WHERE id=2; PREPARE TRANSACTION 'transfer_003';"
docker compose exec -T bank-a psql -U postgres -d banking -c "SET lock_timeout = '3s'; UPDATE accounts SET balance = balance + 100 WHERE id=1;"
docker compose exec -T bank-a psql -U postgres -d banking -c "SELECT gid, prepared, NOW()-prepared AS pending_duration FROM pg_prepared_xacts;"
```

Observed:
```text
SET
ERROR: canceling statement due to lock timeout
CONTEXT: while updating tuple (0,2) in relation "accounts"

transfer_003 | 2026-12-25 00:45:56.565753+00 | 00:03:37.101698
transfer_003 | 2026-12-25 00:45:56.565753+00 | 00:04:09.021587
```

An additional learner command used `lock_timeout = '0s'`, which disables the lock timeout. No completion output was captured for that command. Do not repeat this without an intentional cancellation/recovery plan.

Known controlled ABORT (no COMMIT decision was made):
```powershell
docker compose exec -T bank-a psql -U postgres -d banking -c "ROLLBACK PREPARED 'transfer_003';"
docker compose exec -T bank-b psql -U postgres -d banking -c "ROLLBACK PREPARED 'transfer_003';"
docker compose exec -T bank-a psql -U postgres -d banking -c "SET lock_timeout = '3s'; UPDATE accounts SET balance = balance + 100 WHERE id=1; SELECT * FROM accounts;"
```

Observed both ROLLBACK PREPARED responses, followed by UPDATE 1 and balance **4200** (not the planned 4100). Likely the additional unbounded-wait update also completed once the lock was released; this inference was not independently verified. The two 100-unit additions are separate test deposits, not transfer effects. Final Bank B balance and empty prepared views after experiment 3 were not supplied.

## Staff-level production takeaways

- Timeout means outcome unknown, not failure. Never blindly abort an in-doubt transaction if a participant may have committed.
- Recover a durable, authoritative global decision and retry the prescribed action. A consensus-backed coordinator can improve decision availability; it cannot guarantee progress when dependencies are unreachable.
- Monitor prepared transaction count and age, lock waits, coordinator recovery lag, transaction outcomes and participant availability.
- Prepared locks can block conflicting writes even after the initiating connection closes. Long-lived prepares also interfere with cleanup.
- Prefer a single local transaction when feasible. Consider 2PC for tightly controlled atomic database operations, and Saga for independently committed long-running business workflows with compensation. Saga does not offer global atomicity or isolation.

References: [PostgreSQL PREPARE TRANSACTION](https://www.postgresql.org/docs/17/sql-prepare-transaction.html), [COMMIT PREPARED](https://www.postgresql.org/docs/17/sql-commit-prepared.html).

**Status: three manual experiments complete. Automated coordinator and crash-restart proof are future work.**
