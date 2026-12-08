# Read/write separation

## Objective
Validate that writes on the primary become visible on the asynchronous standby, and that the standby rejects writes.

## Actual evidence
- Primary CREATE TABLE IF NOT EXISTS read_scaling_products (product_id INT PRIMARY KEY, price INT NOT NULL): CREATE TABLE.
- Primary INSERT INTO read_scaling_products VALUES (1,1000) ON CONFLICT (product_id) DO UPDATE SET price=1000: INSERT 0 1.
- Standby SELECT * FROM read_scaling_products: product_id=1, price=1000.
- Standby UPDATE read_scaling_products SET price=800 WHERE product_id=1: ERROR: cannot execute UPDATE in a read-only transaction.

## Interpretation
Replicated data visibility and read-only enforcement verified for this example. No measured replay delay, throughput improvement, load balancing, or failover guarantee. Next: deliberately pause WAL replay to demonstrate stale reads.
