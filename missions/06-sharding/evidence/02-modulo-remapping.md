# Modulo routing expansion

Run `uv run python remapping.py` in labs/write-scaling/sharding-warfare.

```python
moved = sum(i % 3 != i % 4 for i in range(1, 10001))
print(moved)
```

Actual user output:
```text
Total drivers: 10000
Remapped drivers: 7499
Unchanged drivers: 2501
Remapping: 74.99%
```

Changing the modulus changes the destination for most keys. Existing rows remain on their original shards until migrated. This is a routing simulation, not measured migration cost or throughput. Consistent hashing and fixed logical buckets with placement metadata are alternatives. Next: compare consistent hashing with and without virtual nodes.
