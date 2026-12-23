"""Run against the existing disposable PostgreSQL replication lab."""
import subprocess
import time

PRIMARY = "pg-lab-primary"
REPLICA = "pg-lab-standby"


def sql(container, statement):
    return subprocess.run(
        ["docker", "exec", container, "psql", "-X", "-qAt",
         "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d", "postgres",
         "-c", statement],
        check=True, capture_output=True, text=True, timeout=30,
    ).stdout.strip()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def wait_until(condition, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.5)
    raise TimeoutError("Timed out waiting for the standby")


def city(container):
    return sql(container, "SELECT city FROM customer_profile WHERE id = 1;")


def lsn_number(lsn):
    # PostgreSQL LSNs look like 0/50229D8, not ordinary decimal strings.
    high, low = lsn.split("/")
    return (int(high, 16) << 32) + int(low, 16)


def replay_lsn():
    return sql(REPLICA, "SELECT pg_last_wal_replay_lsn();")


def ready(required):
    replayed = replay_lsn()
    return bool(replayed) and lsn_number(replayed) >= lsn_number(required)


def smart_read(required):
    replayed = replay_lsn()
    eligible = bool(replayed) and lsn_number(replayed) >= lsn_number(required)
    target = REPLICA if eligible else PRIMARY
    value = city(target)  # Fresh read snapshot, after checking the LSN.
    print(f"Required LSN: {required}")
    print(f"Replayed LSN: {replayed or 'unavailable'}")
    print(f"Replica eligible: {eligible}")
    print(f"Read routed to: {target}")
    print(f"Customer city: {value}")
    return target, value


def main():
    require(sql(PRIMARY, "SELECT pg_is_in_recovery();") == "f", "Wrong primary role")
    require(sql(REPLICA, "SELECT pg_is_in_recovery();") == "t", "Wrong standby role")
    require(sql(REPLICA, "SELECT pg_get_wal_replay_pause_state();") == "not paused",
            "Standby already paused; resume replay before running")

    print("=== STAGE 1: BASELINE ===")
    sql(PRIMARY, """SET synchronous_commit = on;
        CREATE TABLE IF NOT EXISTS customer_profile (id INT PRIMARY KEY, city TEXT);
        INSERT INTO customer_profile VALUES (1, 'Delhi')
        ON CONFLICT (id) DO UPDATE SET city = 'Delhi';""")
    wait_until(lambda: city(REPLICA) == "Delhi")
    print("Primary and replica: Delhi")

    try:
        print("\n=== STAGE 2: PAUSE REPLAY ===")
        sql(REPLICA, "SELECT pg_wal_replay_pause();")
        wait_until(lambda: sql(REPLICA, "SELECT pg_get_wal_replay_pause_state();") == "paused")
        print("Replica replay paused")

        print("\n=== STAGE 3: UPDATE AND CAPTURE LSN ===")
        sql(PRIMARY, "SET synchronous_commit = on; UPDATE customer_profile SET city = 'Bengaluru' WHERE id = 1;")
        # Previous psql command already committed. Capture a conservative WAL watermark.
        required = sql(PRIMARY, "SELECT pg_current_wal_flush_lsn();")
        print(f"Committed Bengaluru; required LSN: {required}")

        print("\n=== STAGE 4: NAIVE REPLICA READ ===")
        stale = city(REPLICA)
        print(f"Customer city: {stale}")
        require(stale == "Delhi", "Expected the paused replica to return Delhi")

        print("\n=== STAGE 5: LSN-AWARE READ DURING LAG ===")
        require(smart_read(required) == (PRIMARY, "Bengaluru"), "Primary fallback failed")
    finally:
        sql(REPLICA, "SELECT pg_wal_replay_resume();")
        print("\nReplica replay resumed")

    print("\n=== STAGE 6: READ AFTER CATCH-UP ===")
    wait_until(lambda: ready(required))
    require(smart_read(required) == (REPLICA, "Bengaluru"), "Replica routing failed")
    print("\nLSN ROUTING SUCCESSFUL")


if __name__ == "__main__":
    main()
