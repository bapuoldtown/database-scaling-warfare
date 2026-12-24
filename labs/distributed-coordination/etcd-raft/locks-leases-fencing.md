# Missions 8.5–8.6 — Distributed locks, leases and fencing tokens

## Problem
Three application instances run the same job. A local mutex cannot coordinate across machines. An etcd lock provides coordinated exclusive ownership; a lease prevents abandoned ownership from lasting indefinitely. However, an old worker might be paused or disconnected and later resume, even after its lease expired and a new worker acquired the lock.

## Lock evidence (observed)
Two terminals in this directory ran:
```powershell
docker compose exec etcd-a etcdctl --endpoints=http://etcd-a:2379 lock --ttl=10 /warfare/settlement
docker compose exec etcd-b etcdctl --endpoints=http://etcd-b:2379 lock --ttl=10 /warfare/settlement
```
A printed `/warfare/settlement/1eaba2a5ae621b04` and was interrupted with Ctrl+C. B printed `/warfare/settlement/61a5a2a5ae633d04`. Learner's terminal excerpts show distinct ownership keys; exact waiting duration and lease expiry were not measured.
TTL is the lease lifetime without renewal, not a maximum job duration. Healthy sessions renew it. A missed renewal does not instantly release the lock; expiry/revocation removes the attached key. The printed suffix is a lease identifier, **not a monotonically ordered fencing token**.

## Fencing solution
Use an increasing token from the lock key's etcd create_revision when each worker actually acquires ownership. The protected database stores the largest accepted token. Perform token comparison and mutation atomically in one SQL statement. A stale worker that presents an older token is rejected even if its process remains alive.

```text
A acquires lock -> token r1 -> PostgreSQL accepts r1
A loses ownership
B acquires lock -> token r2 > r1 -> PostgreSQL accepts r2
A resumes       -> token r1 -> PostgreSQL rejects old token
```

## Hands-on: actual etcd tokens, PostgreSQL enforcement

Prerequisites: existing three-node etcd lab, existing disposable PostgreSQL container mbr-pg-durable, database database_warfare. Use two PowerShell terminals, from this directory. Release any previous settlement lock with Ctrl+C.

Terminal 1:
```powershell
docker compose exec etcd-a etcdctl --endpoints=http://etcd-a:2379 lock --ttl=10 /warfare/fencing-demo
```
Wait until the ownership key is printed. Terminal 2 (keep PowerShell variables in this terminal):
```powershell
$lockA = docker compose exec -T etcd-a etcdctl get /warfare/fencing-demo/ --prefix -w json | ConvertFrom-Json
$tokenA = [long]$lockA.kvs[0].create_revision
$tokenA
```
Ensure exactly one key exists (no waiting contenders in this demo), token is positive. In production use the exact acquired ownership key, not an arbitrary prefix match.

```powershell
docker start mbr-pg-durable
docker exec mbr-pg-durable pg_isready -U postgres -d database_warfare
docker exec mbr-pg-durable psql -U postgres -d database_warfare -v ON_ERROR_STOP=1 -c "CREATE TABLE IF NOT EXISTS fencing_lab (id int PRIMARY KEY, last_token bigint NOT NULL, processed_by text NOT NULL); INSERT INTO fencing_lab VALUES (1,0,'None') ON CONFLICT (id) DO UPDATE SET last_token=0, processed_by='None';"
docker exec mbr-pg-durable psql -U postgres -d database_warfare -c "UPDATE fencing_lab SET last_token=$tokenA, processed_by='Worker A' WHERE id=1 AND last_token < $tokenA;"
```

Terminal 1: Ctrl+C to release A, then acquire as B (wait for printed ownership key):
```powershell
docker compose exec etcd-b etcdctl --endpoints=http://etcd-b:2379 lock --ttl=10 /warfare/fencing-demo
```
Terminal 2:
```powershell
$lockB = docker compose exec -T etcd-a etcdctl get /warfare/fencing-demo/ --prefix -w json | ConvertFrom-Json
$tokenB = [long]$lockB.kvs[0].create_revision
"tokenA=$tokenA tokenB=$tokenB"
docker exec mbr-pg-durable psql -U postgres -d database_warfare -c "UPDATE fencing_lab SET last_token=$tokenB, processed_by='Worker B' WHERE id=1 AND last_token < $tokenB;"
docker exec mbr-pg-durable psql -U postgres -d database_warfare -c "UPDATE fencing_lab SET last_token=$tokenA, processed_by='STALE Worker A' WHERE id=1 AND last_token < $tokenA;"
docker exec mbr-pg-durable psql -U postgres -d database_warfare -c "SELECT * FROM fencing_lab;"
```
Expected UPDATE 1, UPDATE 0, final owner B with tokenB > tokenA. Release B with Ctrl+C. This emulates an old outstanding write after a normal ownership handover rather than inducing a process pause/lease expiration. Token comparison uses strict inequality because this demo allows one successful update per ownership token. Real multi-write jobs need an appropriate equal-token policy with identity/idempotency checks.

## Limitations and trade-offs
- Fencing only works if every protected write enforces the token atomically; it does not prevent old code from executing or magically fence other side effects.
- The destination must first observe/register the newer token before it rejects an older one. For immediate revocation semantics, additional authorization checks are necessary.
- Revisions increase within a consistent etcd history; disaster restore/reinitialization needs an epoch strategy to avoid token reuse/regression.
- Leases balance recovery time against false expirations. Use bounded retries and idempotent operations; monitor lock wait, lease failures and stale-write rejections.
- Do not reset the protected resource's token in production. The reset above only initializes the isolated lab table.

## Actual fencing evidence — 24 December 2026

Learner captured actual lock-key creation revisions from etcd:
```text
Token A: 8 | Token B: 12
```

PostgreSQL atomic conditional update for B (actual command and result):
```sql
UPDATE fencing_lab SET last_token=12, processed_by='Worker B'
WHERE id=1 AND last_token < 12;
-- UPDATE 1
```

Delayed A write:
```sql
UPDATE fencing_lab SET last_token=8, processed_by='STALE Worker A'
WHERE id=1 AND last_token < 8;
-- UPDATE 0
```

Final actual SELECT:
```text
 id | last_token | processed_by
----+------------+--------------
  1 |         12 | Worker B
(1 row)
```

![Fencing token evidence](assets/fencing-token-evidence.svg)

B's token 12 superseded A's token 8; once token 12 was recorded, the stale token 8 changed zero rows. A's original UPDATE response was not supplied. This is an actual stale-request rejection after handover, not a measured lease-expiration or process-pause experiment. Token advances need not be consecutive; revisions are global to the etcd keyspace. No proof of external side-effect fencing is claimed.

Fencing experiment complete for interview scope; actual stale write rejected.
Reference: [etcd data model](https://etcd.io/docs/v3.5/learning/data_model/).
