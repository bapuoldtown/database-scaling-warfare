# Deadlock warfare: opposing bank transfers

## Problem
Two API replicas transfer money in opposite directions. Accounts 1001 and 1002 each start at 10000. A transfers 1000 from 1001 to 1002; B transfers 500 in reverse. Both debit and credit must commit together. Expected final balances 9500 and 10500.

![Broken versus ordered locking](assets/deadlock-prevention.svg)

## Setup
In a disposable PostgreSQL database, create the table if absent:
```sql
CREATE TABLE mvcc_accounts(account_id BIGINT PRIMARY KEY,balance BIGINT NOT NULL);
INSERT INTO mvcc_accounts VALUES (1001,10000),(1002,10000);
```
Use two psql sessions. End outstanding transactions before resetting balances.

## Reproduce the failure
Execute in order:
1. A: BEGIN; UPDATE mvcc_accounts SET balance=balance-1000 WHERE account_id=1001;
2. B: BEGIN; UPDATE mvcc_accounts SET balance=balance-500 WHERE account_id=1002;
3. A: UPDATE mvcc_accounts SET balance=balance+1000 WHERE account_id=1002;
4. B: UPDATE mvcc_accounts SET balance=balance+500 WHERE account_id=1001;

Predict: can either finish without intervention? Actual PostgreSQL error showed PID 769 waiting for transaction 20154 held by PID 721, and PID 721 waiting for transaction 20158 held by PID 769. B received deadlock detected; A resumed. deadlock_timeout was 1s. Rollback B and commit A. Expected survivor balances 9000/11000; not separately supplied. [Actual error](evidence/11-deadlock-detection.md).

## Fix
Reset both balances to 10000. Both sessions use the same lock acquisition order regardless of transfer direction:
```sql
BEGIN;
SELECT account_id,balance FROM mvcc_accounts
WHERE account_id IN (1001,1002)
ORDER BY account_id FOR UPDATE;
```
Run A first, then B (waits). A executes both transfer updates from steps 1 and 3, commits. B resumes, executes its updates from steps 2 and 4, commits.

## Actual validation
A SELECT returned 10000/10000, both UPDATE 1, COMMIT. B reportedly waited until A committed; its SELECT returned 9000/11000, both UPDATE 1, COMMIT. Final SELECT: 1001=9500, 1002=10500. Total 20000. No deadlock error in fixed run. Wait duration not measured. Default isolation assumed READ COMMITTED; not explicitly shown in this run.

## Tradeoffs and interview
Consistent lock ordering removes this cycle, not all deadlocks involving other resources. All writers must obey ordering. Early locks can increase contention. Keep transactions short. Retry entire transaction on SQLSTATE 40P01 with bounded backoff and jitter. Monitor pg_stat_database.deadlocks; counter validation and Python retry lab pending. This is not a complete banking implementation: funds checks and idempotency omitted.

Q: Why did B wait but not deadlock? A could finish without any resource held by B.
Q: Does SERIALIZABLE prevent deadlocks? No.
Q: Why retry the whole transaction? Earlier work of the victim was aborted.
Q: Is deadlock_timeout a maximum lock wait? No, it schedules deadlock checking; lock_timeout limits lock waits.
