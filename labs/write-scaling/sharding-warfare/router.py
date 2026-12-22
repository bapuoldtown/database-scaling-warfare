"""Compare shard keys; explicitly opt in to replacing the synthetic dataset."""
import argparse
from consistent_hash import ConsistentHash, DRIVERS, OLD_NODES, NEW_NODES


def region(driver):
    if driver <= 8000:
        return "Bengaluru"
    if driver <= 9500:
        return "Mumbai"
    return "Delhi"


def route(driver, strategy, nodes, ring):
    if strategy == "region":
        return {"Bengaluru": "shard0", "Mumbai": "shard1", "Delhi": "shard2"}[region(driver)]
    if strategy == "modulo":
        return nodes[driver % len(nodes)]
    return ring.get_node(driver)


def plan(strategy, nodes):
    ring = ConsistentHash(nodes, 100)
    batches = {node: [] for node in nodes}
    for driver in DRIVERS:
        node = route(driver, strategy, nodes, ring)
        batches[node].append((driver, driver, region(driver), 12.97, 77.59))
    return batches


def seed(batches):
    from db import connections
    with connections(len(batches)) as conns:
        for node, batch in batches.items():
            conn = conns[int(node.removeprefix("shard"))]
            conn.execute("TRUNCATE location_events")
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO location_events "
                    "(event_id, driver_id, region, latitude, longitude) "
                    "VALUES (%s, %s, %s, %s, %s)", batch
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strategy", choices=["region", "modulo", "consistent"], default="consistent")
    parser.add_argument("--shards", choices=[3, 4], type=int, default=3)
    parser.add_argument("--reset-and-seed", action="store_true",
                        help="DESTRUCTIVE: replace rows in the selected lab databases")
    args = parser.parse_args()
    nodes = OLD_NODES if args.shards == 3 else NEW_NODES
    batches = plan(args.strategy, nodes)
    if args.reset_and_seed:
        seed(batches)
    print(f"Strategy: {args.strategy.upper()} ({'seeded' if args.reset_and_seed else 'preview only'})")
    for node, batch in batches.items():
        print(f"{node}: {len(batch)} records")
    print(f"Total: {sum(map(len, batches.values()))}")


if __name__ == "__main__":
    main()
