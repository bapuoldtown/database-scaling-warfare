# Caching visual handbook

## Patterns
![Five caching patterns](https://raw.githubusercontent.com/bapuoldtown/database-scaling-warfare/main/missions/03-read-scaling/assets/cache-patterns.svg)

[Open original image](https://raw.githubusercontent.com/bapuoldtown/database-scaling-warfare/main/missions/03-read-scaling/assets/cache-patterns.svg)

Cache-aside: application loads on miss. Read-through: loader abstraction loads on miss. Write-through: acknowledge after required database and cache writes, with explicit failure handling. Write-behind: acknowledge before database persistence only when the acceptance durability matches requirements. Write-around: database write and invalidate, load on subsequent read.

## Failure scenarios
![Six cache failures](https://raw.githubusercontent.com/bapuoldtown/database-scaling-warfare/main/missions/03-read-scaling/assets/cache-failures.svg)

[Open original image](https://raw.githubusercontent.com/bapuoldtown/database-scaling-warfare/main/missions/03-read-scaling/assets/cache-failures.svg)

## Cold-to-hot key lifecycle
![Stampede and hot key](https://raw.githubusercontent.com/bapuoldtown/database-scaling-warfare/main/missions/03-read-scaling/assets/stampede-hot-key.svg)

[Open original image](https://raw.githubusercontent.com/bapuoldtown/database-scaling-warfare/main/missions/03-read-scaling/assets/stampede-hot-key.svg)

Singleflight shares a result within a process; distributed regeneration lock coordinates loaders across processes. A lease is not a fencing guarantee. Use bounded waits and jitter. Hot-key copies need explicit placement and invalidation; stale-while-revalidate only for acceptable stale data. Bloom filters can have false positives; maintain filter completeness before using negative results to skip DB. Version watermark must survive invalidation and be checked atomically when filling cache. Outbox/CDC alone does not prevent stale repopulation.

## Actual lab evidence
- [Cache aside](evidence/07-redis-cache-aside.md)
- [Workload benchmark](evidence/08-redis-workload-benchmark.md)
- [Stampede](evidence/09-cache-stampede.md)
- [Stampede protection](evidence/10-cache-stampede-protection.md)

20 concurrent requests produced 20 DB queries without protection and 1 with protection. Other failure patterns and combined architecture are conceptual, not benchmarked. SVG assets are standalone static references for future Vercel integration; no app deployment or visual rendering verification performed.
