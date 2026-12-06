# Deadlock detection: opposing bank transfers

## Problem
Two concurrent transfers A: 1001 to 1002 for 1000, B: 1002 to 1001 for 500. Both accounts start at 10000. Source-first locking creates opposite resource acquisition order.

## Reproduce
A BEGIN and debit 1001; B BEGIN and debit 1002; A attempts credit 1002; B attempts credit 1001. All updates use relative arithmetic.

## Actual evidence
Reset UPDATE 2; both balances 10000. deadlock_timeout=1s. A both UPDATE 1, remains in valid open transaction. B first UPDATE 1 then:
```
ERROR: deadlock detected
DETAIL: Process 769 waits for ShareLock on transaction 20154; blocked by process 721.
Process 721 waits for ShareLock on transaction 20158; blocked by process 769.
HINT: See server log for query details.
CONTEXT: while updating tuple (0,19) in relation "mvcc_accounts"
```
B prompt =!# indicates failed transaction. A PID721 XID20154 and B PID769 XID20158 form a cycle. PostgreSQL aborted B, releasing locks and allowing A to resume. SQLSTATE 40P01 is expected but not explicitly printed. Final commit and balances pending.

## Solution
All transfer writers acquire account locks in ascending account_id order before validation and updates. Retry entire aborted transaction with bounded backoff and jitter. Consistent ordering prevents this particular cycle but does not remove contention or all possible deadlocks. Prevention validation pending.
