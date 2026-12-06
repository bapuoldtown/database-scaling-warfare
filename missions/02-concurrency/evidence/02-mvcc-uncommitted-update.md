# MVCC: uncommitted update

Terminal A executed BEGIN; UPDATE mvcc_accounts SET balance = balance - 2000 WHERE account_id = 1001; then both sessions executed SELECT account_id, balance, xmin, xmax, ctid FROM mvcc_accounts;

```text
Terminal A (transaction open)
1001 | 8000 | 18698 | 0 | (0,2)
Terminal B (READ COMMITTED)
1001 | 10000 | 18641 | 18698 | (0,1)
```

Both sessions returned a row. A sees its own update; B sees the previous committed version. Old tuple xmax equals new tuple xmin (18698), consistent with the update replacing the old tuple. Distinct ctids demonstrate distinct physical tuple locations on page zero. Visibility depends on snapshots and transaction status, not xmax alone. No measured query latency or raw-page inspection. Commit visibility remains to be tested.

Next: keep B in an explicit READ COMMITTED transaction, read before A commits, commit A, then read again in the same B transaction.