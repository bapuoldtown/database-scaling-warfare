# READ COMMITTED — non-repeatable read

Actual sequential two-session experiment in mbr-pg-durable, PostgreSQL 17.11, database_warfare.

Terminal B:
```sql
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT balance FROM mvcc_accounts WHERE account_id = 1001;
```
Actual balance: 8000. Prompt database_warfare=*#.

Terminal A:
```sql
BEGIN;
UPDATE mvcc_accounts SET balance = 6000 WHERE account_id = 1001;
COMMIT;
```
Actual UPDATE 1 and COMMIT.

Terminal B, same explicit transaction:
```sql
SELECT balance FROM mvcc_accounts WHERE account_id = 1001;
```
Actual balance: 6000. Prompt database_warfare=*#.

Validated non-repeatable read: ordinary SELECT statements acquire fresh snapshots under READ COMMITTED. Dirty reads were prevented in previous experiment. No latency measurement. Terminal B remains open at evidence capture; commit before next experiment. Next compare REPEATABLE READ.