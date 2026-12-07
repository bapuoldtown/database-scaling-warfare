# Five-client concurrent read benchmark

## Problem
Determine whether concurrent persistent connections improve read throughput before introducing distributed infrastructure.

## Actual results
| Metric | One client | Five clients |
|---|---:|---:|
| Queries | 1877 | 20752 |
| Queries/sec | 187.67 | 2073.86 |
| p50 ms | 2.754 | 2.086 |
| p95 ms | 17.980 | 4.280 |
| p99 ms | 31.574 | 7.420 |
| Max ms | 48.602 | 27.105 |

User reported Docker CPU peak of 98%; no sampled time series or CPU allocation captured. Five clients used persistent psycopg connections, uniform random customer IDs, 100 warm-up queries per worker and approximately 10-second closed-loop measurement.

## Interpretation
Observed throughput ratio 11.05x and p99 reduction 76.5%. Superlinear improvement cannot be attributed to concurrency alone: cache warmth, warm-up volume and background activity differ. Repeat one-client run with comparable conditions. Docker CPU 100% roughly corresponds to one logical CPU's worth of usage, not necessarily full container capacity. Peak alone does not establish saturation.

## Next step
Inspect CPU availability and container limits, then increase concurrency. Compare throughput and tail latency across stages. No saturation or bottleneck established yet; no explicit error counter or production API latency measurement.
