"""Deterministic, database-free regression tests for the placement plan."""
import unittest
from collections import Counter
from consistent_hash import ConsistentHash, DRIVERS, OLD_NODES, NEW_NODES
from router import plan
from migration import validate_sources, EXPECTED_MOVED
from cleanup import validate_before_cleanup, verify


class PlacementTests(unittest.TestCase):
    def test_shard_keys(self):
        for strategy, expected in (
            ("region", [8000, 1500, 500]),
            ("modulo", [3333, 3334, 3333]),
            ("consistent", [3041, 3379, 3580]),
        ):
            self.assertEqual([len(b) for b in plan(strategy, OLD_NODES).values()], expected)
        self.assertEqual(sum(k % 3 != k % 4 for k in DRIVERS), 7499)

    def test_hash_ring(self):
        for count, before, after, moved in (
            (1, [1173, 5212, 3615], [1173, 5212, 79, 3536], 3536),
            (100, [3041, 3379, 3580], [2451, 2663, 2580, 2306], 2306),
        ):
            old = ConsistentHash(OLD_NODES, count)
            new = ConsistentHash(NEW_NODES, count)
            a = Counter(old.get_node(k) for k in DRIVERS)
            b = Counter(new.get_node(k) for k in DRIVERS)
            changes = [k for k in DRIVERS if old.get_node(k) != new.get_node(k)]
            self.assertEqual([a[n] for n in OLD_NODES], before)
            self.assertEqual([b[n] for n in NEW_NODES], after)
            self.assertEqual(len(changes), moved)
            self.assertTrue(all(new.get_node(k) == "shard3" for k in changes))

    def test_migration_validation_and_retry(self):
        sources = [list(b) for b in plan("consistent", OLD_NODES).values()]
        validate_sources(sources)
        dest = [r for batch in sources for r in batch if r[0] in EXPECTED_MOVED]
        remove = validate_before_cleanup(sources, dest)
        self.assertEqual([len(b) for b in remove], [590, 716, 1000])
        with self.assertRaises(RuntimeError):
            validate_before_cleanup(sources, dest[:-1])
        wrong = list(dest)
        wrong[0] = (*wrong[0][:3], 0, 0)
        with self.assertRaises(RuntimeError):
            validate_before_cleanup(sources, wrong)
        cleaned = [[r for r in batch if r[0] not in set(keys)]
                   for batch, keys in zip(sources, remove)]
        self.assertEqual(validate_before_cleanup(cleaned, dest), [[], [], []])
        verify(cleaned + [dest])


if __name__ == "__main__":
    unittest.main()
