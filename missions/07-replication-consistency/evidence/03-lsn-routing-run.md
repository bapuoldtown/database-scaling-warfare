# Mission 7.8 — LSN-aware read routing: recorded run

Dedicated to Baba Khatu Shyam 🙏

## Actual terminal output — December 23, 2026

Executed on Windows against the existing PostgreSQL 16 Docker primary and standby:
```powershell
uv run python .\lsn_router.py
```
```text
=== STAGE 1: BASELINE ===
Primary and replica: Delhi

=== STAGE 2: PAUSE REPLAY ===
Replica replay paused

=== STAGE 3: UPDATE AND CAPTURE LSN ===
Committed Bengaluru; required LSN: 0/50C3D50

=== STAGE 4: NAIVE REPLICA READ ===
Customer city: Delhi

=== STAGE 5: LSN-AWARE READ DURING LAG ===
Required LSN: 0/50C3D50
Replayed LSN: 0/50C3CD8
Replica eligible: False
Read routed to: pg-lab-primary
Customer city: Bengaluru

Replica replay resumed

=== STAGE 6: READ AFTER CATCH-UP ===
Required LSN: 0/50C3D50
Replayed LSN: 0/50C3D50
Replica eligible: True
Read routed to: pg-lab-standby
Customer city: Bengaluru

LSN ROUTING SUCCESSFUL
```

## Interpretation

| Observation | During replay pause | After recovery |
|---|---|---|
| Required watermark | 0/50C3D50 | 0/50C3D50 |
| Replayed WAL position | 0/50C3CD8 | 0/50C3D50 |
| Distance to required watermark | 120 bytes (0x78) | 0 bytes |
| Replica eligible | False | True |
| Selected database | Primary | Standby |
| Returned city | Bengaluru | Bengaluru |

The 120-byte value is a WAL-position difference, not time lag or a measure of row size. Naive replica reading returned Delhi. Routing using the replay watermark preserved read-your-writes in both tested states. Replay was resumed and the script passed all expected-route/value checks. No latency measurements, concurrent workloads or failover tests were taken.

![Routing flow](../assets/lsn-routing-flow.svg)

[Reproduce the experiment and understand the source](../../../labs/distributed-consistency/lsn-routing/README.md).

## Staff design takeaway
Start with primary routing for critical reads. If primary read traffic is a bottleneck, use an authenticated session watermark, replay eligibility, bounded wait or primary fallback. Only offload to eligible replicas. Verify valid timeline lineage, role, and fresh snapshots during failover; the lab uses fixed topology.
