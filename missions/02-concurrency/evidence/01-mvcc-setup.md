# MVCC setup evidence

Container mbr-pg-durable, PostgreSQL 17.11 (Debian 17.11-1.pgdg12+2), database database_warfare. Two independent psql sessions connected.

Terminal A successfully executed:
```sql
CREATE TABLE mvcc_accounts (account_id BIGINT PRIMARY KEY, balance BIGINT NOT NULL);
INSERT INTO mvcc_accounts VALUES (1001, 10000);
SELECT * FROM mvcc_accounts;
```
Actual result: account_id 1001, balance 10000, one row.

Terminal B executed SHOW transaction_isolation; actual result: read committed.

Setup verified. Concurrent update and snapshot visibility experiment pending.