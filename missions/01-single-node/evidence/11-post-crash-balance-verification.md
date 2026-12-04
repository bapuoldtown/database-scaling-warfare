# Evidence 011 — Post-crash committed balance verification

Date: 2026-12-04
Container: warfare-crash-lab
PostgreSQL: 17.11 (Debian 17.11-1.pgdg13+2)

## Actual command and output

```text
PS C:\Users\91740> docker exec -it warfare-crash-lab psql -U postgres
psql (17.11 (Debian 17.11-1.pgdg13+2))
Type "help" for help.

postgres=# select * from accounts;
 account_id | balance
------------+---------
       1001 |     800
(1 row)
```

## Result

The row for account 1001 was readable after the container was abruptly killed and PostgreSQL completed automatic recovery. The observed balance is 800, matching the intended committed update in this lab.

Combined with the recovery logs in [Evidence 010](10-automatic-crash-recovery.md), this verifies that PostgreSQL performed automatic WAL recovery and the expected committed value was present after restart.

## Important evidence boundary

The earlier buffer inspection showed block 0 dirty at one observation point, but does not prove the page remained dirty at the exact moment of the crash; background writeback may have occurred. This was a container process crash, not a host power-loss test. The lab demonstrates automatic crash recovery and post-restart data verification, not a full physical-storage durability certification.

## Mental model
1. Commit the balance change with normal synchronous commit.
2. Abruptly terminate the isolated PostgreSQL container.
3. PostgreSQL detects an unclean shutdown.
4. PostgreSQL replays WAL from the checkpoint redo position.
5. The server becomes ready and the committed balance (800) is visible.

## Interview takeaway
A committed transaction can survive a process crash even if its data page had not yet been written from shared buffers to the relation file, because WAL provides the recovery information. Checkpoints establish a redo position and reduce recovery work; they do not replace WAL.
