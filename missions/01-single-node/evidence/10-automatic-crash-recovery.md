# Automatic crash recovery — actual evidence

PostgreSQL 17.11, isolated warfare-crash-lab, 2026-12-04 UTC.

## Selected actual log lines
```text
01:37:12.832 checkpoint complete: wrote 69 buffers (0.4%); ... total=1.959 s; ... lsn=0/1544608, redo lsn=0/15445B0
01:41:55.113 FATAL: terminating connection due to unexpected postmaster exit
01:42:17.097 LOG: database system was not properly shut down; automatic recovery in progress
01:42:17.130 LOG: redo starts at 0/15445B0
01:42:17.133 LOG: invalid record length at 0/157F878: expected at least 24, got 0
01:42:17.133 LOG: redo done at 0/157F840 system usage: CPU: user: 0.00 s, system: 0.00 s, elapsed: 0.00 s
01:42:17.157 LOG: checkpoint starting: end-of-recovery immediate wait
01:42:17.464 LOG: checkpoint complete: wrote 49 buffers (0.3%); ... total=0.317 s; ... lsn=0/157F878, redo lsn=0/157F878
01:42:17.624 LOG: database system is ready to accept connections
```

## Mental model
1. Detect unclean shutdown.
2. Start WAL redo at the checkpoint redo LSN.
3. Replay required records.
4. Establish a new checkpoint.
5. Accept connections.

The checkpoint redo LSN and recovery start LSN match exactly: 0/15445B0. The invalid record length message is consistent with reaching the end of valid WAL in this successful recovery context, not by itself evidence of corruption. The initial graceful shutdown in the supplied logs belongs to container initialization, not the later crash.

## Staff interview takeaway
Checkpoints bound recovery work by advancing the redo position. WAL replay may redo physical changes including uncommitted changes; transaction visibility ensures uncommitted changes are not visible after recovery. Redo elapsed time is not total restart downtime.

## Evidence boundary
Automatic recovery and readiness are verified. The post-recovery account balance is still pending, as is the uncommitted transaction test. The logs do not prove the account page remained dirty until the crash, or prove power-loss durability. Selected log lines are abbreviated with ellipses where indicated.
