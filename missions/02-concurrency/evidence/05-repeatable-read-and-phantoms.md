# REPEATABLE READ and phantom prevention

Terminal B: BEGIN ISOLATION LEVEL REPEATABLE READ; SELECT account_id,balance FROM mvcc_accounts WHERE balance > 3000; returned 1001,4000. The second identical SELECT returned 1001,4000, with transaction prompt =*# both times.

Terminal A: BEGIN; UPDATE mvcc_accounts SET balance=2000 WHERE account_id=1001; INSERT INTO mvcc_accounts VALUES (1002,7000); COMMIT; actual UPDATE 1, INSERT 0 1, COMMIT.

Under the instructed interleaving (B first SELECT, A commit, B second SELECT), this demonstrates stable snapshot visibility and phantom prevention. Separate terminal transcripts do not independently establish intersession ordering. A fresh read after B commits remains to be captured. Expected fresh filtered result: 1002,7000. A separate primary-key read would show 1001,2000. No latency benchmark performed.

PostgreSQL REPEATABLE READ implements snapshot isolation, which prevents dirty reads, non-repeatable reads and phantom reads, but allows write skew. Next: write skew and SERIALIZABLE.