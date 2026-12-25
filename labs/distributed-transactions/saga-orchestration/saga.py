import subprocess
import sys
from pathlib import Path
from uuid import uuid4

compose_file = (
    Path(__file__).resolve().parent.parent
    / "two-phase-commit"
    / "compose.yaml"
)


def execute(service, sql):
    result = subprocess.run(
        [
            "docker", "compose",
            "-f", str(compose_file),
            "exec", "-T", service,
            "psql", "-U", "postgres",
            "-d", "banking",
            "-v", "ON_ERROR_STOP=1",
            "-Atq", "-c", sql
        ],
        capture_output=True,
        text=True,
        check=True
    )
    return result.stdout.strip()


def setup():
    execute("bank-a", """
        CREATE TABLE IF NOT EXISTS saga_inventory (
            id INT PRIMARY KEY,
            stock INT NOT NULL CHECK (stock >= 0)
        );

        INSERT INTO saga_inventory VALUES (1, 10)
        ON CONFLICT DO NOTHING;

        CREATE TABLE IF NOT EXISTS saga_reservations (
            order_id TEXT PRIMARY KEY,
            status TEXT NOT NULL
        );
    """)

    execute("bank-b", """
        CREATE TABLE IF NOT EXISTS saga_payments (
            order_id TEXT PRIMARY KEY,
            amount INT NOT NULL,
            status TEXT NOT NULL
        );
    """)


def reserve_inventory(order_id):
    return execute("bank-a", f"""
        WITH reserved AS (
            UPDATE saga_inventory
            SET stock = stock - 1
            WHERE id = 1 AND stock > 0
            RETURNING id
        )
        INSERT INTO saga_reservations
        SELECT '{order_id}', 'RESERVED'
        FROM reserved
        RETURNING status;
    """)


def charge_payment(order_id):
    execute("bank-b", f"""
        INSERT INTO saga_payments
        VALUES ('{order_id}', 1000, 'CHARGED');
    """)


def refund_payment(order_id):
    execute("bank-b", f"""
        UPDATE saga_payments
        SET status = 'REFUNDED'
        WHERE order_id = '{order_id}'
        AND status = 'CHARGED';
    """)


def release_inventory(order_id):
    execute("bank-a", f"""
        WITH released AS (
            UPDATE saga_reservations
            SET status = 'RELEASED'
            WHERE order_id = '{order_id}'
            AND status = 'RESERVED'
            RETURNING order_id
        )
        UPDATE saga_inventory
        SET stock = stock + 1
        WHERE id = 1
        AND EXISTS (SELECT 1 FROM released);
    """)


def show_state(order_id):
    stock = execute("bank-a", """
        SELECT stock FROM saga_inventory WHERE id = 1;
    """)
    reservation = execute("bank-a", f"""
        SELECT status FROM saga_reservations
        WHERE order_id = '{order_id}';
    """)
    payment = execute("bank-b", f"""
        SELECT status FROM saga_payments
        WHERE order_id = '{order_id}';
    """)

    print(f"Available stock: {stock}")
    print(f"Reservation: {reservation}")
    print(f"Payment: {payment}")


def orchestrate(fail_shipping):
    order_id = uuid4().hex
    print(f"\nORDER: {order_id}")

    if not reserve_inventory(order_id):
        print("ORDER REJECTED: insufficient inventory")
        return

    print("1. Inventory reserved and committed")
    charge_payment(order_id)
    print("2. Payment charged and committed")

    if fail_shipping:
        print("3. Shipping failed")
        print("\nSTARTING COMPENSATION")

        refund_payment(order_id)
        print("4. Payment refunded")
        release_inventory(order_id)
        print("5. Inventory released")
        print("\nORDER CANCELLED")
    else:
        print("3. Shipping succeeded")
        print("\nORDER CONFIRMED")

    show_state(order_id)


setup()
orchestrate("--fail" in sys.argv)
