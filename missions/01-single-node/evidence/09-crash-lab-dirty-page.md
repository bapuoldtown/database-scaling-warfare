# Crash lab — dirty page observation

Actual SQL:
```sql
SELECT bufferid, relblocknumber, isdirty
FROM pg_buffercache
WHERE relfilenode = pg_relation_filenode('accounts')
AND reldatabase = (SELECT oid FROM pg_database WHERE datname = current_database())
AND relforknumber = 0;
```
Actual result: bufferid 382, relblocknumber 0, isdirty t.

This proves the page was dirty at observation time. The updated balance and COMMIT output have not yet been supplied. Background writeback may occur before the crash. The next experiment uses SIGKILL on the isolated warfare-crash-lab container, restarts it and inspects recovery logs and account balance. A process crash does not simulate power loss or prove physical storage durability.
