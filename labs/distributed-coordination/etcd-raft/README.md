# Chapter 8 — Consensus and coordination: etcd Raft lab

## Problem
Three application or database nodes need one authoritative coordination state even when a member fails. Simply detecting a failure or copying data is not sufficient: a majority must agree on the ordered coordination log. etcd provides a real Raft-backed key-value store for exercising these guarantees.

## Solution
Three etcd voters with independent persistent volumes, one Docker network. Static peer membership (port 2380); clients use port 2379. No host ports, no authentication/TLS: isolated disposable teaching cluster only, not production or independent AZs.

```text
 Client -> any reachable etcd member
                   |
               Raft leader
             /             \
       follower          follower
        quorum: 2 of 3 voters
```

## Start (PowerShell)

```powershell
docker compose config
docker compose up -d
docker compose ps
docker compose exec -T etcd-a etcdctl --endpoints=http://etcd-a:2379,http://etcd-b:2379,http://etcd-c:2379 endpoint status -w table
docker compose exec -T etcd-a etcdctl --endpoints=http://etcd-a:2379,http://etcd-b:2379,http://etcd-c:2379 endpoint health
```

Start all three together; a new three-voter cluster requires a majority to elect a leader. Repeat status/health until all healthy. Identify IS LEADER, RAFT TERM, RAFT INDEX and RAFT APPLIED INDEX. Do not assume A is the leader.

## Mission 8.1 / 8.3 — leader election and replicated log

```powershell
docker compose exec -T etcd-a etcdctl --endpoints=http://etcd-a:2379 put /warfare/order/1 CREATED
docker compose exec -T etcd-b etcdctl --endpoints=http://etcd-b:2379 get /warfare/order/1
```

Record initial status. Stop the actual elected leader (replace service name according to IS LEADER). From a surviving member, run endpoint status against the two live services and PUT/GET a new value. Observe leader, term and committed value. Start the stopped member and verify all three healthy and converged.

## Mission 8.2 — loss of quorum

Stop two members, preserving a known surviving member. Attempt a PUT with a short command timeout via that member; expect no successful commit acknowledgement. Restart the other members, verify health and inspect the key (a timeout is not in general proof a write was never committed; verify outcome). This models crash/outage and quorum loss, not a true network partition. During a 1-vs-2 partition, the minority cannot commit a new Raft entry; external resources still require fencing.

## Production trade-offs
- Majority is floor(N/2)+1. Three voters tolerate one unavailable voter; five tolerate two.
- One leader per term, elected by votes with log freshness checks. Consensus is not simply a heartbeat mechanism.
- A successful etcd write is committed through a quorum; not all members must have already applied it when the client receives success.
- Lost majority prevents progress for new writes, preserving safety; leader changes can increase latency.
- An etcd leader is not automatically a PostgreSQL primary or application job leader. Patroni or application election logic uses etcd as a coordination store.
- Production deployments need TLS, access control, independent failure domains, monitoring and backup/restore.

## Cleanup

```powershell
docker compose down
```

Volumes retained. Delete only this isolated lab's volumes if intentionally resetting with `docker compose down -v`.

Evidence status: [Actual Raft election results, protocol diagrams and Paxos comparison](raft-paxos-evidence.md). Leader failover B → C, successful writes and final convergence observed. Quorum-loss write response not captured; network partition and Paxos are conceptual scenarios.

References: [clustering](https://etcd.io/docs/v3.5/op-guide/clustering/), [endpoint status](https://etcd.io/docs/v3.5/tutorials/how-to-check-cluster-status/).
