# LSN-aware replica routing — Mission 7.8

Dedicated to Baba Khatu Shyam 🙏

## Problem
A customer updates their city, receives acknowledgement and immediately reads the old value from a lagging standby. We want read-your-writes without permanently directing every read to the primary.

![LSN-aware routing flow](../../../missions/07-replication-consistency/assets/lsn-routing-flow.svg)

## Run
Prerequisites: existing disposable PostgreSQL containers `pg-lab-primary` and `pg-lab-standby` on the same replication timeline, Docker, Python 3.10+ (uv optional), connected streaming standby, normal WAL replay. Uses Python standard library and docker exec psql; no new package or password needed. **Only run against your isolated lab:** this resets customer_profile id=1 and briefly pauses standby replay.

From this folder:
```powershell
uv run python lsn_router.py
```

| Stage | Code action | Why |
|---|---|---|
| 1 | Set both copies to Delhi and verify standby | Known baseline |
| 2 | Pause WAL replay, verify paused | Reproduce lag while WAL can still stream |
| 3 | Commit Bengaluru on primary, then capture pg_current_wal_flush_lsn() | Conservative position at or beyond locally durable commit |
| 4 | Read replica directly | Expose the stale read |
| 5 | Compare pg_last_wal_replay_lsn() against watermark using numeric LSNs | Route to primary when replay is behind |
| 6 | Resume replay, wait for catch-up, route to replica | Preserve freshness and recover read scalability |

The script checks the expected city and route, and attempts replay resume in a finally block. If interrupted externally or recovery fails, manually run:
```powershell
docker exec pg-lab-standby psql -U postgres -c "SELECT pg_wal_replay_resume();"
```

## Production design
Capture a watermark after a successful durable commit. Propagate it through trusted session metadata or an authenticated client token. On the next consistency-sensitive read, choose a replica whose replay position is at or beyond the watermark; if no eligible replica exists, read the current primary or wait within a bounded deadline. Never compare raw LSN strings lexicographically. Use fresh snapshots, verify cluster identity and timeline lineage across failovers, handle replica failures, and preserve the required business guarantee if the acknowledged commit was lost. A watermark can include concurrent WAL beyond the transaction, so it may conservatively trigger fallback.

Authorization and freshness are separate decisions. Not every read requires read-your-writes. Start with primary routing for critical reads; consider LSN-aware routing once primary read load is a bottleneck. Real applications use connection pools and timeouts rather than launching psql per query.

## Evidence
The earlier [physical stale-read experiment](../../../missions/07-replication-consistency/evidence/02-stale-reads-wal-replay.md) was observed on the local lab. The expected new script results are Delhi on naive replica read, Bengaluru from primary during lag, then Bengaluru from replica after catch-up. The learner executed the script successfully: [actual terminal evidence and LSN measurements](../../../missions/07-replication-consistency/evidence/03-lsn-routing-run.md). This is a fixed-topology teaching lab, not a failover-safe production router.
