# Experiment 001.5 — B-tree leaf and tuple reference

## Actual learner output

```text
SELECT * FROM bt_page_stats('accounts_pkey', 1);
 blkno | type | live_items | dead_items | avg_item_size | page_size | free_size | btpo_prev | btpo_next | btpo_level | btpo_flags
-------+------+------------+------------+---------------+-----------+-----------+-----------+-----------+------------+------------
     1 | l    |          1 |          0 |            16 |      8192 |      8128 |         0 |         0 |          0 |          3
(1 row)

SELECT itemoffset, ctid, itemlen, data FROM bt_page_items('accounts_pkey', 1);
 itemoffset | ctid  | itemlen |          data
------------+-------+---------+-------------------------
          1 | (0,1) |      16 | e9 03 00 00 00 00 00 00
(1 row)
```

## Mental model
- The leaf contains one index entry, with 16-byte index tuple length.
- The key bytes decode as little-endian BIGINT 1001 (0x03e9).
- The heap reference (0,1) identifies block 0, item offset 1, not a byte offset.
- The referenced tuple may be the starting point of a HOT chain; the current visible tuple can have a different CTID.
- Index lookup follows the reference and applies visibility rules when needed.

## Evidence boundary
Actual index page metadata and key bytes observed. Current visible heap tuple location, HOT chain and query plan not yet verified. pageinspect reads through PostgreSQL's buffer manager, not necessarily directly from persistent storage. No performance measurement claimed.

## Next step
`SELECT ctid, account_id, balance FROM accounts WHERE account_id = 1001;`
