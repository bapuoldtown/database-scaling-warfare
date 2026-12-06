# MemTable mutation before flush — actual evidence

After the requested balance update, the learner supplied:

```powershell
docker exec warfare-cassandra nodetool tablestats database_warfare.accounts
```

| Metric | Previous | Current |
|---|---:|---:|
| Write count | 1 | 2 |
| SSTable count | 1 | 1 |
| Memtable cell count | 0 | 1 |
| Memtable data size | 0 | 57 |
| Space used (live) | 5081 | 5081 |
| Memtable switch count | 1 | 1 |
| Pending flushes | 0 | 0 |
| Number of partitions (estimate) | 1 | 2 |

The active memtable now contains a mutation while the existing SSTable remains. The partition estimate is not an exact distinct-key count; versions of the same partition can contribute across structures.

Conceptual expected state: MemTable account 1001 balance 8000; SSTable 1 account 1001 balance 10000. The update and SELECT transcripts were not supplied, so these values are expected rather than independently verified in this step. No file checksum comparison, commit log sync observation or compaction-disable confirmation was supplied.

Next: manually flush the accounts table, inspect SSTable count and physical files, and verify the current balance. Restore automatic compaction after the controlled experiment.
