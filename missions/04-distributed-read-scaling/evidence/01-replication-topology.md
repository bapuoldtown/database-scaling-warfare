# Replication topology validation

## Objective
Reuse existing PostgreSQL nodes for distributed read scaling without modifying the single-node benchmark database.

## Actual evidence
Both containers started successfully. `pg-lab-primary`: `SELECT pg_is_in_recovery()` returned `t`; `pg_stat_replication` returned zero rows. `pg-lab-standby`: recovery returned `f`; `pg_stat_replication` returned application_name=walreceiver, client_addr=172.21.0.2, state=streaming, sync_state=async.

## Interpretation
Container names are reversed relative to runtime roles. Use pg-lab-standby as primary and pg-lab-primary as replica. Streaming is not proof of zero replay lag or read availability. No data visibility or throughput experiment yet. Both nodes run on one local host, so this is not proof of independent failure domains or production horizontal scaling.
