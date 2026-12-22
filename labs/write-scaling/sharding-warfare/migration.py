"""Offline copy and validate: keep source rows until destination is verified."""
from consistent_hash import ConsistentHash, DRIVERS, OLD_NODES, NEW_NODES

old_ring = ConsistentHash(OLD_NODES, 100)
new_ring = ConsistentHash(NEW_NODES, 100)
EXPECTED_IDS = set(DRIVERS)
EXPECTED_MOVED = {k for k in DRIVERS if new_ring.get_node(k) == "shard3"}


def validate_sources(source_rows):
    seen = set()
    for index, rows in enumerate(source_rows):
        for row in rows:
            event, driver = row[:2]
            if event != driver or event in seen or old_ring.get_node(driver) != f"shard{index}":
                raise RuntimeError(f"Invalid initial source placement: {row}")
            seen.add(event)
    if seen != EXPECTED_IDS:
        raise RuntimeError("Expected complete 10,000-row initial dataset")


def migrate():
    from db import COLUMNS, connections, rows
    with connections(4) as conns:
        sources = [rows(conn) for conn in conns[:3]]
        validate_sources(sources)
        destination = conns[3]
        planned = {
            row[0]: row for batch in sources for row in batch
            if new_ring.get_node(row[1]) == "shard3"
        }
        if set(planned) != EXPECTED_MOVED:
            raise RuntimeError("Unexpected migration plan")
        existing = {row[0]: row for row in rows(destination)}
        if any(planned.get(key) != row for key, row in existing.items()):
            raise RuntimeError("Unexpected or conflicting destination data; abort")
        with destination.cursor() as cur:
            cur.executemany(
                f"INSERT INTO location_events ({COLUMNS}) VALUES "
                "(%s, %s, %s, %s, %s, %s) ON CONFLICT (event_id) DO NOTHING",
                list(planned.values()),
            )
        if {row[0]: row for row in rows(destination)} != planned:
            raise RuntimeError("Destination payload validation failed")
        destination.commit()
        for i, batch in enumerate(sources):
            count = sum(row[0] in planned for row in batch)
            print(f"Shard {i} -> Shard 3: {count} records validated")
        print(f"Total copied: {len(planned)}")
        print("Migration copy successful\nOriginal records preserved")


if __name__ == "__main__":
    migrate()
