# Checkpoint — mental model and evidence

## Mental model
1. Transactions modify shared-buffer pages.
2. WAL protects committed changes under normal durable commit settings.
3. Dirty pages accumulate.
4. Checkpoints ensure required dirty pages are written and synchronized.
5. Checkpoint information establishes a redo position for crash recovery.

## Actual observation
Previous buffer 2080, block 0: isdirty = t.

```text
 bufferid | relblocknumber | isdirty
----------+----------------+---------
     2080 |              0 | f
(1 row)
```

The same buffer is now clean. Checkpoints do not empty shared buffers. The learner did not supply the CHECKPOINT command output or durability settings, so the precise cause of cleaning is not independently established; background writeback is also possible.

## Tradeoff
Frequent checkpoints can increase write I/O and full-page WAL images; less frequent checkpoints can increase crash recovery work. PostgreSQL triggers checkpoints based on checkpoint_timeout and WAL volume (max_wal_size is a soft limit). checkpoint_completion_target spreads checkpoint writes.

## Next
Inspect SHOW checkpoint_timeout; SHOW max_wal_size; SHOW checkpoint_completion_target; and pg_stat_checkpointer on PostgreSQL 17.
