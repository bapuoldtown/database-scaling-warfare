# Replication hostname correction

The existing primary and standby container names were reversed. Inspected sender_host on the replica, which returned pg-lab-standby, port 5432, streaming. Preserved existing primary_conninfo parameters and replaced only the host with pg-lab-primary using ALTER SYSTEM. Stopped the replica, swapped container names via pg-lab-temp, restarted the replica. No promotion or volume deletion performed.

## Actual validation
- pg-lab-primary: pg_is_in_recovery() = f
- pg-lab-standby: pg_is_in_recovery() = t
- Primary pg_stat_replication: walreceiver | streaming | async

Replication credentials intentionally omitted. Streaming is confirmed, but replay lag and replicated data visibility are not yet measured. No production availability or throughput claims.
