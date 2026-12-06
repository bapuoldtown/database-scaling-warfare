# Concurrency warfare — guided learning
This guide connects reproducible experiments to production problems. Evidence is separate from predictions.

## 1. MVCC: readers during an uncommitted withdrawal
Problem: an API reads an account while another API updates it. Should it see uncommitted money?
```mermaid
sequenceDiagram
participant A as Writer
participant DB as PostgreSQL
participant B as Reader
A->>DB: BEGIN; UPDATE balance to 8000
B->>DB: SELECT balance
DB-->>B: 10000 (committed version)
A->>DB: COMMIT
B->>DB: SELECT balance
DB-->>B: 8000 (new READ COMMITTED snapshot)
```
Setup: in a disposable PostgreSQL database create mvcc_accounts(account_id BIGINT PRIMARY KEY, balance BIGINT NOT NULL); insert (1001,10000),(1002,7000). Use two psql sessions connected to the same database. A: BEGIN; UPDATE mvcc_accounts SET balance=8000 WHERE account_id=1001; B: SELECT balance FROM mvcc_accounts WHERE account_id=1001; A: COMMIT; B: repeat SELECT. Predict before running. MVCC preserves committed visibility without ordinary readers waiting for row updates. Long snapshots can delay vacuum. [Evidence](evidence/02-mvcc-uncommitted-update.md).

## 2. Isolation: changing results during a report
Problem: a report reads an account twice while another request changes it. READ COMMITTED takes a new snapshot per statement; REPEATABLE READ keeps a transaction snapshot. Reset balance to 10000. B: BEGIN ISOLATION LEVEL READ COMMITTED; SELECT balance FROM mvcc_accounts WHERE account_id=1001; A: UPDATE mvcc_accounts SET balance=8000 WHERE account_id=1001; B: repeat SELECT; COMMIT. Repeat with REPEATABLE READ after resetting. For phantoms, B reads WHERE balance>3000 twice while A inserts a new qualifying account (use an unused ID). PostgreSQL RR prevents this phantom in the same transaction.
```mermaid
flowchart LR
R1[First read 10000] --> W[Concurrent commit 8000]
W --> RC[RC second read 8000]
W --> RR[RR second read 10000]
```
Tradeoff: stable snapshots do not guarantee cross-row invariants. [RC evidence](evidence/04-read-committed-non-repeatable-read.md) | [RR evidence](evidence/05-repeatable-read-and-phantoms.md).

## 3. Write skew: hospital staffing
Problem: at least one doctor must remain on duty. Two doctors independently see two on duty and each switches off their own row.
```mermaid
flowchart TD
S[Two doctors on duty] --> A[A reads count 2]
S --> B[B reads count 2]
A --> X[A switches doctor 1 off]
B --> Y[B switches doctor 2 off]
X --> Z[Zero doctors on duty]
Y --> Z
```
Setup: CREATE TABLE doctors(doctor_id INT PRIMARY KEY,on_duty BOOLEAN NOT NULL); INSERT INTO doctors VALUES (1,true),(2,true); both sessions BEGIN ISOLATION LEVEL REPEATABLE READ; SELECT count(*) FROM doctors WHERE on_duty; A updates doctor 1 to false and commits; B updates doctor 2 to false and commits. Check final count. Reset both true and repeat with SERIALIZABLE: expect one serialization failure; rollback and retry entire transaction, rechecking count before updating. SSI detects dangerous dependencies, not merely conflicting row writes. Tradeoff: retries and dependency tracking. [Write skew](evidence/06-write-skew.md) | [SSI](evidence/07-serializable-write-skew-prevention.md) | [Retry](evidence/08-serializable-retry-validation.md).

## 4. Lost update: concurrent withdrawals
Problem: balance 10000, A withdraws 2000 and B withdraws 3000. Expected 5000, but application-side stale calculations overwrite each other.
```mermaid
sequenceDiagram
participant A
participant DB
participant B
A->>DB: SELECT balance = 10000
B->>DB: SELECT balance = 10000
A->>DB: UPDATE balance = 8000; COMMIT
B->>DB: UPDATE balance = 7000; COMMIT
Note over DB: Incorrect balance 7000
```
Reset account 1001 to 10000. Both sessions BEGIN ISOLATION LEVEL READ COMMITTED; SELECT balance,xmin FROM mvcc_accounts WHERE account_id=1001; A: UPDATE mvcc_accounts SET balance=8000 WHERE account_id=1001; COMMIT; B: UPDATE mvcc_accounts SET balance=7000 WHERE account_id=1001; COMMIT; SELECT balance FROM mvcc_accounts WHERE account_id=1001; Actual evidence: both saw xmin 19790, final 7000. [Evidence](evidence/09-lost-update.md).
Fix: UPDATE mvcc_accounts SET balance=balance-2000 WHERE account_id=1001 AND balance>=2000; concurrent second deduction uses 3000. Check affected rows. Atomic update correctness final verification pending in our lab. For complex logic use optimistic CAS or SELECT FOR UPDATE within one transaction. Tradeoff: hot rows still serialize; optimistic retries can amplify load.

## 5. Implicit locking: slow API and exhausted connection pool
Problem: one request leaves a transaction open after UPDATE. Other requests wait despite the blocker being idle.
```mermaid
flowchart LR
B[PID 769 active] -->|transactionid wait| A[PID 721 idle in transaction]
C[Observer] --> B
```
A: BEGIN; UPDATE mvcc_accounts SET balance=balance-2000 WHERE account_id=1001; do not commit. B: BEGIN; UPDATE mvcc_accounts SET balance=balance-3000 WHERE account_id=1001; C: SELECT pid,state,wait_event_type,wait_event,pg_blocking_pids(pid) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid(); A commits, B resumes, B commits. Actual blocker relationship validated; final balance not yet supplied. RETURNING is unrelated to locking. Keep transactions short. [Evidence](evidence/10-implicit-row-lock-observability.md) | [Locking notes](locking-mental-model.md).

## 6. Deadlock: opposing bank transfers
Problem: A transfers 1000 from account 1001 to 1002, B transfers 500 in reverse. Each locks its source first.
```mermaid
flowchart LR
A[Transaction A holds 1001] -->|waits for 1002| B[Transaction B holds 1002]
B -->|waits for 1001| A
```
First rollback any open lab transactions (release A first if B is blocked). Reset both balances to 10000. A: BEGIN; UPDATE mvcc_accounts SET balance=balance-1000 WHERE account_id=1001; B: BEGIN; UPDATE mvcc_accounts SET balance=balance-500 WHERE account_id=1002; A: UPDATE mvcc_accounts SET balance=balance+1000 WHERE account_id=1002; B: UPDATE mvcc_accounts SET balance=balance+500 WHERE account_id=1001; Predict: PostgreSQL detects cycle and aborts one transaction (40P01). Rollback victim and commit survivor after its update completes. Actual deadlock evidence pending.
Prevention: every transfer locks accounts in ascending account_id order before business checks and updates, regardless of transfer direction. SELECT account_id,balance FROM mvcc_accounts WHERE account_id IN (1001,1002) ORDER BY account_id FOR UPDATE; inside transaction. Consistent ordering prevents this cycle, not every possible deadlock across other resources. Retry entire victim transaction with bounded backoff and jitter. Monitor pg_stat_database.deadlocks. deadlock_timeout triggers a check, lock_timeout limits lock waiting, statement_timeout limits statement duration. Prevention lab pending.

## Interview decision map
- Simple single-row arithmetic: conditional atomic UPDATE.
- Complex read-modify-write: optimistic version CAS or pessimistic row locking.
- Cross-row invariants: SERIALIZABLE with whole-transaction retry or appropriate explicit coordination.
- Lock contention: inspect blockers and transaction duration.
- Deadlock: consistent lock ordering plus whole-transaction retry.
- Correctness is not scalability: hot rows can remain bottlenecks.
