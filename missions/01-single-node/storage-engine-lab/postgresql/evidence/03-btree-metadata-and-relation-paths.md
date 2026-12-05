# Experiment 001.3 — B-tree metadata and relation paths

## Actual learner evidence

```text
database_warfare=# CREATE UNIQUE INDEX accounts_pkey
ON public.accounts USING btree (account_id);
ERROR:  relation "accounts_pkey" already exists
database_warfare=# CREATE EXTENSION IF NOT EXISTS pageinspect;
NOTICE:  extension "pageinspect" already exists, skipping
CREATE EXTENSION
database_warfare=# SELECT root, level, fastroot, fastlevel
FROM bt_metap('accounts_pkey');
 root | level | fastroot | fastlevel
------+-------+----------+-----------
    1 |     0 |        1 |         0
(1 row)

database_warfare=# SELECT
    pg_relation_filepath('accounts') AS heap_file,
    pg_relation_filepath('accounts_pkey') AS index_file;
    heap_file     |    index_file
------------------+------------------
 base/49312/49374 | base/49312/49377
(1 row)
```

## Mental model
- The primary key already has a unique B-tree index; recreating it is unnecessary.
- B-tree block 0 is metadata; root block 1 is at level 0, so the root is itself a leaf.
- The heap and index have separate main-fork relation paths.
- The paths are relative to the data directory, previously observed as `/var/lib/postgresql/data`.

## Evidence boundary
SQL metadata confirms the paths and tree root level. OS file existence, sizes, individual index entries and query performance remain to be inspected. No benchmark conclusion is claimed.

## Next experiment
From a separate terminal, use `docker exec mbr-pg-durable ls -lh /var/lib/postgresql/data/base/49312/49374 /var/lib/postgresql/data/base/49312/49377` to inspect both files.
