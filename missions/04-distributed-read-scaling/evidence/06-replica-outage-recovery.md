# Replica outage and recovery

## Problem
A read replica becomes unavailable. Verify whether the primary remains readable and whether replication reconnects after restart.

## Actual evidence
- docker stop pg-lab-standby: success.
- Primary SELECT * FROM read_scaling_products: product_id=1, price=800.
- Primary pg_stat_replication: zero rows.
- docker start pg-lab-standby: success.
- Primary pg_stat_replication: walreceiver | streaming.

## Interpretation
Primary read availability during replica outage and subsequent streaming reconnection verified. Write availability, automatic application routing, recovery duration and post-restart replay convergence were not independently tested in this experiment. Both containers share a host.

## Production design
Health and lag aware routing, bounded fallback, circuit breakers, load shedding, and N+1 capacity. Do not blindly redirect all replica traffic to the primary.
