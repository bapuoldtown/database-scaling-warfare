# Durability configuration — actual evidence

Database: database_warfare

```sql
SHOW synchronous_commit;
-- on
SHOW fsync;
-- on
SHOW full_page_writes;
-- on
```

## Mental model
- synchronous_commit: normal commit waits for required WAL durability.
- fsync: PostgreSQL synchronizes required writes to storage.
- full_page_writes: protects against torn pages during recovery by normally logging a full-page image on first modification after a checkpoint.

## Interview takeaway
Commit does not require the modified data page itself to be persisted. Durable WAL supports recovery, assuming storage honors synchronization requests.

## Evidence boundary
These settings were observed in the existing database session. They do not independently prove physical storage durability or crash recovery. The crash experiment remains pending and will use an isolated disposable PostgreSQL instance.
