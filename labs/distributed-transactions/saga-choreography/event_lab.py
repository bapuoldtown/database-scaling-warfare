import json
import subprocess
import sys
from pathlib import Path
from uuid import UUID

from confluent_kafka import Producer, Consumer

COMPOSE = str(
    Path(__file__).resolve().parent.parent
    / "two-phase-commit"
    / "compose.yaml"
)
BROKERS = "localhost:29092,localhost:39092,localhost:49092"
TOPIC = "warfare.saga.events"


def sql(service, query):
    result = subprocess.run(
        [
            "docker", "compose", "-f", COMPOSE,
            "exec", "-T", service,
            "psql", "-U", "postgres", "-d", "banking",
            "-v", "ON_ERROR_STOP=1", "-Atq", "-c", query
        ],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return result.stdout.strip()


def relay(simulate_crash=False):
    row = sql("bank-a", """
        SELECT row_to_json(e)
        FROM (
            SELECT event_id, aggregate_id, event_type, payload
            FROM choreo_outbox
            WHERE published = FALSE
            ORDER BY created_at
            LIMIT 1
        ) e;
    """)
    if not row:
        print("No pending outbox events")
        return
    event = json.loads(row)
    event_id = str(UUID(event["event_id"]))
    producer = Producer({
        "bootstrap.servers": BROKERS,
        "acks": "all",
        "enable.idempotence": True
    })
    delivery = []
    producer.produce(
        TOPIC, key=event["aggregate_id"],
        value=json.dumps(event),
        on_delivery=lambda err, msg: delivery.append(err)
    )
    remaining = producer.flush(15)
    if remaining or delivery != [None]:
        raise RuntimeError("Kafka delivery not confirmed")
    print("Kafka acknowledged:", event_id)
    if simulate_crash:
        print("SIMULATED CRASH: Outbox remains pending")
        return
    sql("bank-a", f"""
        UPDATE choreo_outbox SET published = TRUE
        WHERE event_id = '{event_id}';
    """)
    print("Outbox marked published")


def consume():
    sql("bank-b", """
        CREATE TABLE IF NOT EXISTS choreo_inventory (
            id INT PRIMARY KEY,
            stock INT CHECK (stock >= 0)
        );
        INSERT INTO choreo_inventory VALUES (1, 10)
        ON CONFLICT DO NOTHING;
        CREATE TABLE IF NOT EXISTS choreo_inbox (
            event_id UUID PRIMARY KEY
        );
    """)
    consumer = Consumer({
        "bootstrap.servers": BROKERS,
        "group.id": "warfare-inventory-v1",
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False
    })
    consumer.subscribe([TOPIC])
    try:
        for _ in range(2):
            msg = consumer.poll(30)
            if msg is None:
                print("No more events received")
                break
            if msg.error():
                raise RuntimeError(msg.error())
            event = json.loads(msg.value())
            event_id = str(UUID(event["event_id"]))
            if event["event_type"] != "OrderCreated":
                consumer.commit(message=msg, asynchronous=False)
                continue
            if event["payload"]["quantity"] != 1:
                raise ValueError("Lab supports quantity 1")
            outcome = sql("bank-b", f"""
                WITH claimed AS (
                    INSERT INTO choreo_inbox VALUES ('{event_id}')
                    ON CONFLICT DO NOTHING RETURNING event_id
                ),
                reserved AS (
                    UPDATE choreo_inventory SET stock = stock - 1
                    WHERE id = 1 AND stock > 0
                    AND EXISTS (SELECT 1 FROM claimed)
                    RETURNING stock
                )
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM reserved)
                        THEN 'PROCESSED'
                    WHEN EXISTS (SELECT 1 FROM claimed)
                        THEN 'OUT_OF_STOCK'
                    ELSE 'DUPLICATE_IGNORED'
                END;
            """)
            print(event_id, outcome)
            consumer.commit(message=msg, asynchronous=False)
    finally:
        consumer.close()
    print("Stock:", sql(
        "bank-b", "SELECT stock FROM choreo_inventory WHERE id=1;"
    ))
    print("Inbox count:", sql(
        "bank-b", "SELECT COUNT(*) FROM choreo_inbox;"
    ))


if sys.argv[1] == "relay":
    relay("--crash" in sys.argv)
elif sys.argv[1] == "consume":
    consume()
