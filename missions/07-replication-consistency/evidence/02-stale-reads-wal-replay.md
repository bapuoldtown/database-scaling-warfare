# Mission 7.7 — WAL replay lag and read-your-writes

Dedicated to Baba Khatu Shyam 🙏

## Problem
A successful write to the primary does not automatically make that write visible on a replica. A customer updates their city and then may read their old profile.

## Actual lab evidence — December 23, 2026

PowerShell commands and relevant recorded results:

```powershell
docker exec pg-lab-primary psql -U postgres -c "CREATE TABLE IF NOT EXISTS customer_profile (id INT PRIMARY KEY, city TEXT); INSERT INTO customer_profile VALUES (1,'Delhi') ON CONFLICT (id) DO UPDATE SET city = 'Delhi';"
# CREATE TABLE
# INSERT 0 1
docker exec pg-lab-standby psql -U postgres -c "SELECT * FROM customer_profile;"
# 1 | Delhi
docker exec pg-lab-standby psql -U postgres -c "SELECT pg_wal_replay_pause();"
docker exec pg-lab-standby psql -U postgres -c "SELECT pg_get_wal_replay_pause_state();"
# paused
docker exec pg-lab-primary psql -U postgres -c "SET synchronous_commit = on; UPDATE customer_profile SET city = 'Bengaluru' WHERE id = 1;"
# SET
# UPDATE 1
docker exec pg-lab-primary psql -U postgres -c "SELECT * FROM customer_profile;"
# 1 | Bengaluru
docker exec pg-lab-standby psql -U postgres -c "SELECT * FROM customer_profile;"
# 1 | Delhi
docker exec pg-lab-standby psql -U postgres -c "SELECT pg_wal_replay_resume();"
docker exec pg-lab-standby psql -U postgres -c "SELECT * FROM customer_profile;"
# 1 | Bengaluru
```

The standby replay was explicitly paused and resumed. The primary accepted the update while the standby read still returned the older city. The final standby read after replay resumed returned `1 | Bengaluru`, confirming convergence in this run.

Earlier in this lab synchronous standby configuration was instructed and the learner observed waiting ACK during standby outage and success following recovery. The exact sync_state and flush/replay LSN during this particular stale-read experiment were not captured, so durable receipt on the secondary is not independently verified here.

## Mental model
```text
Client write -> Primary durable WAL -> ACK (according to configured commit level)
                      |
                      v
                 Standby WAL received/flushed
                      |
                      X  Replay deliberately paused
                      |
                 Standby table still shows Delhi
```
WAL durability and read visibility differ. With a required synchronous standby and synchronous_commit=on, the primary waits for standby WAL flush, not replay. With remote_apply it waits for replay on the required synchronous standby.

## Production mitigation
1. Route consistency-sensitive post-write reads to the current primary; tradeoff: read load and failover handling.
2. Capture a WAL position after commit and allow replica reads only once replay has reached that position on the same valid timeline; bounded wait or fallback to primary. Use a fresh read snapshot; account for topology changes.
3. Use synchronous_commit=remote_apply for selected transactions, with explicit routing to participating replicas. Tradeoff: extra replay latency and availability dependence.

Read-your-writes is a session guarantee, not a claim of global linearizability. A database can still satisfy eventual consistency while returning a stale post-write read. Do not leave WAL replay paused in a production or active lab system.

## Observe lag
```sql
SELECT application_name, sync_state, flush_lsn, replay_lsn,
       pg_wal_lsn_diff(flush_lsn, replay_lsn) AS apply_backlog_bytes
FROM pg_stat_replication;
```
Missing replication rows mean no connected sender is visible, not zero lag.
