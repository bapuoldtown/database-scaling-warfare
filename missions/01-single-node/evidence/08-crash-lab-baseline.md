# Crash recovery lab — baseline evidence

Container: warfare-crash-lab (isolated from existing experiments).
PostgreSQL: 17.11 (Debian 17.11-1.pgdg13+2).

Observed successful commands:
```sql
CREATE TABLE accounts (account_id BIGINT PRIMARY KEY, balance BIGINT NOT NULL);
INSERT INTO accounts VALUES (1001, 1000);
CHECKPOINT;
SELECT * FROM accounts;
```
Observed output: CREATE TABLE, INSERT 0 1, CHECKPOINT, account_id 1001 / balance 1000.

Mental model: establish a checkpointed baseline before committing a new balance and simulating an abrupt process crash. Next planned balance: 800. No crash or recovery has been observed yet. The physical page bytes have not been independently inspected. Background writeback can occur before the crash, so a dirty page observation is not proof it remains dirty at crash time.
