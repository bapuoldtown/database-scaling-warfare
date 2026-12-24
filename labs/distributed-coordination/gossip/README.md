# Mission 8.7 — Gossip protocol

## Problem
A distributed cluster must share membership and health observations without every node constantly broadcasting to every other node. A node may learn that another member is suspected unavailable; other peers need to hear the observation.

## Solution
Periodic peer-to-peer exchanges spread information incrementally. Each node contacts a small number of peers; recipients relay the information in subsequent rounds. Real systems need versioning and failure-detection rules, and suspicion is not proof of failure. Cassandra uses gossip for cluster state dissemination.

```text
Round 0: A knows the update
Round 1: A exchanges with B
Round 2: A/B exchange with C/D
Later: the rumor reaches more peers
```

## Run
From this directory: `uv run python gossip.py` (standard library only). The seeded simulation uses 12 peers, one exchange initiated per node per round, and two disconnected groups for three rounds. After healing, information spreads across both groups. Exchanges use a round-start snapshot, not real sockets. Output counts are expected until someone runs it; they are not Cassandra metrics. 

## Trade-offs
- Gossip scales dissemination by limiting per-node fanout; convergence takes time and is probabilistic.
- During a partition, an observation cannot reach unreachable peers. On healing it may converge.
- Gossip is not consensus: agreement on a unique lock owner, transaction or leader requires stronger mechanisms.
- In real clusters, use heartbeat/version information and failure detector suspicion; do not declare a node failed solely because one peer says so.
- Production monitoring: dissemination lag, membership churn, network delays and false suspicions.

Reference: [Apache Cassandra architecture: Gossip](https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html).

Learner output pending.
