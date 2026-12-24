# Mission 8.7 — Gossip protocol

## Problem and mental model

How do 100 database nodes learn which peers exist and which are reachable without a central membership server?

Each node periodically exchanges versioned state with peers, including information learned about other peers. Information spreads over successive exchanges. Cassandra's failure detector uses heartbeat arrival history to assess reachability; graceful shutdown can also be announced directly. Gossip is not quorum consensus, a distributed lock, or replication of customer rows.

![Measured Cassandra lifecycle, with illustrative peer links](cassandra-gossip-observed.svg)

## Real hands-on: Cassandra 5.0, December 24, 2026

Learner executed these commands on Windows PowerShell using the existing [three-node Cassandra quorum lab](../../distributed-consistency/cassandra-quorum/). The following tables and excerpts transcribe the learner's actual terminal output. Peer links in the diagram are explanatory, not captured packets.

### 1. Healthy cluster: inspect two observers

```powershell
cd labs/distributed-consistency/cassandra-quorum
docker compose up -d
docker compose exec -T cass-a nodetool status
docker compose exec -T cass-a nodetool gossipinfo | Select-String '(^/|generation:|heartbeat:|STATUS_WITH_PORT:)'
docker compose exec -T cass-b nodetool gossipinfo | Select-String '(^/|generation:|heartbeat:|STATUS_WITH_PORT:)'
```

Run from the repository root. All three members must be UN before proceeding. Initially nodetool returned "Server is not initialized yet"; retry after startup, rather than recreating volumes.

| Endpoint | Generation | Heartbeat (A, earlier) | Heartbeat (B, later) | Status |
|---|---:|---:|---:|---|
| 172.26.0.2 | 1798097614 | 46 | 93 | NORMAL |
| 172.26.0.3 | 1798097584 | 76 | 123 | NORMAL |
| 172.26.0.4 | 1798097585 | 75 | 122 | NORMAL |

All heartbeat versions increased by 47 between these snapshots; this does not measure exact gossip latency. Some additional 172.27.x.x endpoints had generation 0 and heartbeat -1; they were not active members in nodetool status. Their origin was not established.

Generation distinguishes incarnations of a node; heartbeat versions progress within an incarnation.

### 2. Graceful shutdown: inspect surviving peers

```powershell
docker compose stop cass-c
Start-Sleep -Seconds 15
docker compose exec -T cass-a nodetool status
docker compose exec -T cass-b nodetool status
docker compose exec -T cass-a nodetool gossipinfo | Select-String '(^/|generation:|heartbeat:|STATUS_WITH_PORT:)'
```

Both observers reported the following membership states:

```text
DN  172.26.0.3
UN  172.26.0.2
UN  172.26.0.4
```

Gossip state from A:

```text
/172.26.0.2
  generation:1798097614
  heartbeat:367
  STATUS_WITH_PORT:22:NORMAL,-1842774032844453676
/172.26.0.3
  generation:1798097584
  heartbeat:2147483647
  STATUS_WITH_PORT:232:shutdown,true
/172.26.0.4
  generation:1798097585
  heartbeat:396
  STATUS_WITH_PORT:22:NORMAL,-1228966504002184485
```

The maximum signed 32-bit heartbeat value is a special shutdown marker in this run, not billions of observed heartbeats. DN means down with normal ring membership; the node has not been removed from the ring.

This was a **graceful shutdown**, not a sudden crash or network partition. The 15-second wait is not an exact failure detection benchmark. Both observers had learned the shutdown by the time of their checks.

### 3. Recovery: restart the same member

```powershell
docker compose start cass-c
docker compose exec -T cass-a nodetool status
# Repeat after Cassandra has initialized:
docker compose exec -T cass-a nodetool status
docker compose exec -T cass-a nodetool gossipinfo | Select-String '(^/|generation:|heartbeat:|STATUS_WITH_PORT:)'
```

First observation: C still DN, then all three nodes UN. C retained its host ID (94d34060-165f-44fc-a8ae-36c9ff7f7f62). The final gossip snapshot:

```text
/172.26.0.2
  generation:1798097614
  heartbeat:541
  STATUS_WITH_PORT:22:NORMAL,-1842774032844453676
/172.26.0.3
  generation:1798098092
  heartbeat:45
  STATUS_WITH_PORT:22:NORMAL,-1481045932964163107
/172.26.0.4
  generation:1798097585
  heartbeat:570
  STATUS_WITH_PORT:22:NORMAL,-1228966504002184485
```

C's generation advanced, heartbeat returned to an ordinary version, and status became NORMAL. A and B retained their generations. This verifies membership recovery from A's perspective, not full data repair or measured convergence across all peers.

## Staff-level design decisions

| Requirement | Mechanism | Tradeoff |
|---|---|---|
| Spread cluster membership | Gossip | Temporary divergence, network traffic |
| Suspect unreachable peers | Failure detector | False suspicions versus detection speed |
| Agree on one committed order of operations | Raft or suitable consensus | Quorum dependency and coordination latency |
| Reconcile missed user writes | Hinted handoff / repair, as appropriate | Storage, network and operational cost |

Monitor live/unreachable endpoints, membership churn, messaging latency and dropped messages, request errors and repair health. A network partition can look like a crash; do not infer permanent failure or safe removal from suspicion alone. Do not use gossip alone to enforce a unique payment, inventory reservation or lock owner.

## Optional Python simulation (separate from measured Cassandra evidence)

From this gossip directory, run `uv run python gossip.py` (standard library only). It uses 12 peers, one exchange initiated per node per round, and disconnected groups for three rounds. Exchanges use a round-start snapshot rather than sockets. The learner has not supplied simulation results; the real Cassandra evidence above is independent.

Reference: [Apache Cassandra architecture: Gossip](https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html).

**Status: real hands-on completed; simulation optional.**

Dedicated to Baba Khatu Shyam, in the spirit of sharing learning.
