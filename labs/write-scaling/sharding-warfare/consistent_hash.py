"""Route keys clockwise to the first token on a SHA-256 hash ring."""
import hashlib
from bisect import bisect_left
from collections import Counter

OLD_NODES = ["shard0", "shard1", "shard2"]
NEW_NODES = OLD_NODES + ["shard3"]
DRIVERS = range(1, 10001)


def hash_key(key):
    return int(hashlib.sha256(str(key).encode()).hexdigest(), 16)


class ConsistentHash:
    def __init__(self, nodes, virtual_nodes=100):
        if not nodes or virtual_nodes < 1 or len(set(nodes)) != len(nodes):
            raise ValueError("Provide unique nodes and a positive token count")
        self.ring = {
            hash_key(f"{node}:{i}"): node
            for node in nodes for i in range(virtual_nodes)
        }
        self.positions = sorted(self.ring)

    def get_node(self, key):
        position = hash_key(key)
        index = bisect_left(self.positions, position)
        return self.ring[self.positions[index % len(self.positions)]]


def experiment(virtual_nodes):
    old = ConsistentHash(OLD_NODES, virtual_nodes)
    new = ConsistentHash(NEW_NODES, virtual_nodes)
    before = Counter(old.get_node(k) for k in DRIVERS)
    after = Counter(new.get_node(k) for k in DRIVERS)
    moved = sum(old.get_node(k) != new.get_node(k) for k in DRIVERS)
    print(f"\nVirtual nodes per shard: {virtual_nodes}")
    for label, nodes, counts in (
        ("BEFORE", OLD_NODES, before), ("AFTER", NEW_NODES, after)
    ):
        print(label)
        for node in nodes:
            print(f"{node}: {counts[node]} drivers")
    print(f"Remapped: {moved} / {len(DRIVERS)} ({moved / len(DRIVERS):.2%})")


if __name__ == "__main__":
    for count in (1, 100):
        experiment(count)
