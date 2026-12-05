# Experiment 001.6 — Visible heap tuple

## Actual learner output

```text
SELECT ctid, account_id, balance FROM accounts WHERE account_id = 1001;
 ctid  | account_id | balance
-------+------------+---------
 (0,2) |       1001 |    9500
(1 row)
```

Earlier B-tree inspection showed key 1001 referencing (0,1). The visible row is now at (0,2). This is consistent with a HOT update after modifying the non-indexed balance column, but the heap chain or redirect has not yet been inspected. The SELECT does not establish that the planner used the index.

## Next experiment
```sql
SELECT lp, lp_flags, t_ctid, t_infomask2,
       (heap_tuple_infomask_flags(t_infomask, t_infomask2)).raw_flags AS flags
FROM heap_page_items(get_raw_page('accounts', 0));
```
Inspect HOT flags or a redirect line pointer. A pruned original tuple may no longer retain its original bytes. No performance claim has been measured.
