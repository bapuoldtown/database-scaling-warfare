# Sharding Warfare — hands-on Python + PostgreSQL

Dedicated to Baba Khatu Shyam 🙏 — learn by seeing the problem, running the code and explaining the tradeoff.

**Goal:** route 10,000 driver GPS events across three databases, add a fourth database, and move only the affected records without losing data.

![Sharding and migration flow](../../../missions/06-sharding/assets/sharding-flow.svg)

See the [chapter and actual terminal evidence](../../../missions/06-sharding/README.md). This is a reconstructed, guarded version of the code used in the December 22 lab. It uses the same topology and deterministic hash function; CLI safety flags and automated tests were added for readers.

## 1. Which file does what?

| File | Problem it solves | What to observe |
|---|---|---|
| [router.py](router.py) | Select a database for each GPS event and optionally seed it | Region skew vs balanced driver-based placement |
| [remapping.py](remapping.py) | Show the cost of changing `driver_id % N` | 7,499 keys change owners when 3 becomes 4 |
| [consistent_hash.py](consistent_hash.py) | Hash drivers and virtual node tokens; binary-search clockwise | 100 tokens per shard give more balanced ownership and 2,306 moved keys |
| [migration.py](migration.py) | Compare old/new rings; copy affected rows; validate full payloads | Originals survive; destination gets 2,306 records |
| [cleanup.py](cleanup.py) | Validate copies before deleting obsolete originals; verify final layout | 10,000 unique records, zero duplicates/missing/wrong placement |
| [db.py](db.py) | Share connection settings and read helpers | Port mapping from shard number to DB |
| [compose.yaml](compose.yaml), [schema.sql](schema.sql) | Provision independent local PostgreSQL instances and their table | Actual physical storage, not just an in-memory simulation |
| [test_sharding.py](test_sharding.py) | Regression-test deterministic placement and migration validation | Tests for missing/mismatched copies and cleanup retries |

### Mental model

- **Router:** a receptionist checks the driver ID and sends a write to its assigned database.
- **Modulo:** changing the number of databases changes the arithmetic for most drivers.
- **Consistent hash:** each driver resides at a fixed hash position. The next token clockwise determines its database. Adding tokens only changes the ranges they take over.
- **Virtual nodes:** many tokens per physical database, not extra databases or copies. More tokens improve expected balance, at metadata and movement-management cost.
- **Migration:** changing the routing rule does not move physical rows. The copy step does.
- **Cleanup:** remove old rows only after verifying the destination and coordinating cutover.

## 2. Run the lab (PowerShell or Bash)

Prerequisites: Docker Compose, Python 3.10+, uv. Run these commands from this folder in a fresh disposable lab. Existing containers with the same names or ports must be stopped separately. Use a separate lab; do not run against production.

```powershell
uv sync
uv run python -m unittest -v
docker compose up -d --wait shard0 shard1 shard2
```

The SQL schema is automatically installed on first initialization. Each shard is independent and listens on localhost only: ports 5601, 5602, 5603 and (later) 5604. The default password is a disposable example, not a production credential.

### Compare placement before writing

```powershell
uv run python router.py --strategy region
uv run python router.py --strategy modulo
uv run python remapping.py
uv run python consistent_hash.py
```

These commands are read-only simulations. They do not contact PostgreSQL. Compare the counts rather than memorizing an algorithm.

### Seed the three physical shards

**Warning:** the next command truncates the lab's three `location_events` tables. On your already completed 4-shard lab, skip the seeding and migration stages. Do not run against valuable data.

```powershell
uv run python router.py --strategy consistent --shards 3 --reset-and-seed
docker compose up -d --wait shard3
```

The three shards should contain 3,041, 3,379 and 3,580 records. The newly initialized fourth shard must be empty. Existing Docker volumes do not rerun the schema initialization; inspect or use a fresh disposable setup.

### Offline migration and cutover

Stop all application reads/writes during copy, validation and cleanup. This lab has no live application, so there is no live router to switch. In a real offline migration, deploy the new topology before resuming traffic; keep clients paused until final verification.

```powershell
uv run python migration.py
uv run python router.py --strategy consistent --shards 4
uv run python cleanup.py --confirm-offline-cutover
uv run python cleanup.py --verify-only
```

After migration, the destination has 2,306 copied records and the original three databases still hold 10,000. Only after validation is cleanup permitted. The four-shard routing preview is read-only. Do NOT reseed with four shards: that would erase the evidence of migration.

The final placement should be 2,451 / 2,663 / 2,580 / 2,306. The original hands-on run reported zero missing records, zero duplicate records and zero incorrect placement. These Python scripts use explicit validation instead of silently accepting conflicting rows.

## 3. Staff-level production tradeoffs

| Question | Answer |
|---|---|
| Why not shard by region? | It can improve locality, but uneven regional traffic overloads one shard. |
| Why not modulo? | Simple and fast, but changing the divisor remaps much of the dataset. |
| Why virtual nodes? | More evenly spread hash intervals; no extra physical database required. They do not fix an intrinsically hot individual driver key. |
| When do we add a shard? | When measured write throughput, storage capacity or latency requires it. Virtual nodes distribute ownership; they do not add hardware capacity. |
| Why copy before deleting? | A routing change alone cannot make old data appear in the destination. Verify before removing the recoverable original. |
| How to migrate online? | Backfill + CDC (or carefully coordinated dual writes), validate, fence stale writers, publish versioned routing, then clean up after a rollback window. |

**Scope:** this is an offline, synthetic lab; one event per driver, no replication, no distributed transaction, no concurrent writers. The cleanup commits once per shard, so partial cleanup is possible; retry only while traffic is stopped and verified destination data is unchanged. A copy retry before cleanup is idempotent for the same payload; after partial cleanup use the cleanup retry, not migration. Do not interpret this as a zero-downtime production migration. Real systems need throttling, durable progress, topology versioning, reconciliation, rollback planning and monitoring.

## 4. Verification

The deterministic Python unit tests reproduce the recorded ring counts and check migration validation with in-memory rows. Full physical PostgreSQL execution of this reconstructed version is not claimed; the [original experiment evidence](../../../missions/06-sharding/evidence/) records the actual user-run Docker lab.
