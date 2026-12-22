"""Validate the copied data, remove only obsolete source rows, verify globally."""
import argparse
from collections import Counter
from migration import EXPECTED_IDS, EXPECTED_MOVED, old_ring, new_ring


def validate_before_cleanup(sources, destination):
    dest = {row[0]: row for row in destination}
    if set(dest) != EXPECTED_MOVED or any(row[0] != row[1] for row in destination):
        raise RuntimeError("Destination does not contain the expected moved keys")
    seen = set()
    for i, batch in enumerate(sources):
        for row in batch:
            event, driver = row[:2]
            if event != driver or event in seen or old_ring.get_node(driver) != f"shard{i}":
                raise RuntimeError(f"Invalid source placement: {row}")
            if event in EXPECTED_MOVED and dest.get(event) != row:
                raise RuntimeError(f"Destination payload mismatch: {event}")
            seen.add(event)
    if seen | set(dest) != EXPECTED_IDS:
        raise RuntimeError("Missing or unexpected keys; abort")
    return [[row[0] for row in batch if row[0] in EXPECTED_MOVED] for batch in sources]


def verify(conn_rows):
    keys = Counter(row[0] for batch in conn_rows for row in batch)
    duplicate = sum(n - 1 for n in keys.values())
    missing = len(EXPECTED_IDS - keys.keys())
    unexpected = len(keys.keys() - EXPECTED_IDS)
    incorrect = sum(
        event != driver or new_ring.get_node(driver) != f"shard{i}"
        for i, batch in enumerate(conn_rows) for event, driver, *_ in batch
    )
    for i, batch in enumerate(conn_rows):
        print(f"Shard {i}: {len(batch)} records")
    print(f"Total unique records: {len(keys)}")
    print(f"Duplicate records: {duplicate}")
    print(f"Missing records: {missing}")
    print(f"Unexpected records: {unexpected}")
    print(f"Incorrect shard placement: {incorrect}")
    if duplicate or missing or unexpected or incorrect:
        raise RuntimeError("Final validation failed")
    print("SHARD MIGRATION SUCCESSFUL")


def main():
    from db import connections, rows
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-offline-cutover", action="store_true",
                        help="Confirm writers are paused and routing will use the new ring")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    if not (args.confirm_offline_cutover or args.verify_only):
        parser.error("Use --verify-only or --confirm-offline-cutover")
    with connections(4) as conns:
        if not args.verify_only:
            snapshot = [rows(conn) for conn in conns]
            obsolete = validate_before_cleanup(snapshot[:3], snapshot[3])
            # Source deletes are local transactions, NOT one distributed transaction.
            for i, keys in enumerate(obsolete):
                removed = conns[i].execute(
                    "DELETE FROM location_events WHERE event_id = ANY(%s)", (keys,)
                ).rowcount
                conns[i].commit()
                print(f"Shard {i}: {removed} obsolete records removed")
        verify([rows(conn) for conn in conns])


if __name__ == "__main__":
    main()
