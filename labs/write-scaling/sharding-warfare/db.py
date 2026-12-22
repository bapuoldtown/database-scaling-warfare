"""Shared local-lab database settings; never point these scripts at production."""
from contextlib import ExitStack, contextmanager
import os
import psycopg

COLUMNS = "event_id, driver_id, region, latitude, longitude, recorded_at"
SELECT = f"SELECT {COLUMNS} FROM location_events"


def connect(shard):
    return psycopg.connect(
        host="127.0.0.1", port=5601 + shard, dbname="gps",
        user="postgres", password=os.getenv("LAB_POSTGRES_PASSWORD", "warfare_lab"),
    )


@contextmanager
def connections(count):
    with ExitStack() as stack:
        yield [stack.enter_context(connect(i)) for i in range(count)]


def rows(conn):
    return conn.execute(SELECT).fetchall()
