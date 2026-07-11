"""Import Robinhood equity order history from saved JSON into SQLite.

Why this file exists:
The Robinhood connector can show order data inside Codex, but the local Python
app cannot directly call that connector by itself. So the safe workflow is:

1. Use the connector to fetch order pages.
2. Save the fetched JSON into ``data/imports``.
3. Run this importer to normalize the JSON into SQLite tables.

Beginner vocabulary:
- Raw data: the original broker record, stored mostly unchanged.
- Normalized data: the same record split into consistent database columns.
- Execution: a fill event. One order can have zero, one, or many executions.
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from database import connect, initialize_database


BASE_DIR = Path(__file__).resolve().parent
EXPORT_DIR = BASE_DIR / "exports" / "main_account"


def utc_now() -> str:
    """Return the current time in UTC for import-run audit records."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def as_float(value: Any) -> float | None:
    """Convert broker numeric strings to floats while keeping missing values as None."""
    if value is None:
        return None
    if value == "":
        return None
    return float(value)


def load_orders_from_file(path: Path) -> list[dict[str, Any]]:
    """Read one saved connector JSON file and return its order list.

    The importer accepts two shapes:
    - {"orders": [...]} for a plain export.
    - {"data": {"orders": [...]}} for a direct connector-style response.
    """
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "orders" in payload:
        return payload["orders"]
    if "data" in payload and "orders" in payload["data"]:
        return payload["data"]["orders"]
    raise ValueError(f"No orders list found in {path}")


def create_import_run(account_number: str, source_file: Path, notes: str | None) -> int:
    """Create one audit row that says where this import came from."""
    with connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO broker_import_runs (
                broker, account_number, account_label, import_scope,
                source_file, started_at, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Robinhood",
                account_number,
                "main/default individual margin account",
                "equity_orders",
                str(source_file),
                utc_now(),
                notes,
            ),
        )
        return int(cursor.lastrowid)


def insert_order(import_run_id: int, account_number: str, order: dict[str, Any]) -> int:
    """Insert or replace one raw broker order and its executions."""
    dollar_amount = order.get("dollar_based_amount")
    amount_value = None
    amount_currency = None
    if isinstance(dollar_amount, dict):
        amount_value = as_float(dollar_amount.get("amount"))
        amount_currency = dollar_amount.get("currency_code")

    executions = order.get("executions") or []

    with connect() as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO broker_orders (
                id, import_run_id, account_number, instrument_id, symbol, side,
                order_type, state, quantity, cumulative_quantity, limit_price,
                stop_price, average_price, fees, dollar_amount, dollar_currency,
                time_in_force, market_hours, trigger_type, placed_agent,
                created_at, last_transaction_at, raw_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order["id"],
                import_run_id,
                account_number,
                order.get("instrument_id"),
                order.get("symbol"),
                order.get("side"),
                order.get("type"),
                order.get("state"),
                as_float(order.get("quantity")),
                as_float(order.get("cumulative_quantity")),
                as_float(order.get("price")),
                as_float(order.get("stop_price")),
                as_float(order.get("average_price")),
                as_float(order.get("fees")),
                amount_value,
                amount_currency,
                order.get("time_in_force"),
                order.get("market_hours"),
                order.get("trigger"),
                order.get("placed_agent"),
                order.get("created_at"),
                order.get("last_transaction_at"),
                json.dumps(order, sort_keys=True),
            ),
        )

        for execution in executions:
            connection.execute(
                """
                INSERT OR REPLACE INTO broker_order_executions (
                    id, order_id, import_run_id, price, quantity, fees,
                    executed_at, raw_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    execution["id"],
                    order["id"],
                    import_run_id,
                    as_float(execution.get("price")),
                    as_float(execution.get("quantity")),
                    as_float(execution.get("fees")),
                    execution.get("timestamp"),
                    json.dumps(execution, sort_keys=True),
                ),
            )
        return len(executions)


def export_summary_csv() -> Path:
    """Export a symbol-level summary so the history is easy to inspect."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = EXPORT_DIR / "broker_order_summary.csv"
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT
                symbol, order_count, filled_orders, cancelled_orders,
                filled_buy_quantity, filled_sell_quantity,
                first_order_at, latest_order_at
            FROM broker_order_summary
            ORDER BY order_count DESC, symbol
            """
        ).fetchall()

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "symbol",
                "order_count",
                "filled_orders",
                "cancelled_orders",
                "filled_buy_quantity",
                "filled_sell_quantity",
                "first_order_at",
                "latest_order_at",
            ]
        )
        for row in rows:
            writer.writerow(row)
    return output_path


def import_file(path: Path, account_number: str, notes: str | None = None) -> tuple[int, int, int, Path]:
    """Import one saved Robinhood JSON file and return counts plus CSV path."""
    initialize_database()
    orders = load_orders_from_file(path)
    import_run_id = create_import_run(account_number, path, notes)

    execution_count = 0
    for order in orders:
        execution_count += insert_order(import_run_id, account_number, order)

    with connect() as connection:
        connection.execute(
            """
            UPDATE broker_import_runs
            SET completed_at = ?, order_count = ?, execution_count = ?
            WHERE id = ?
            """,
            (utc_now(), len(orders), execution_count, import_run_id),
        )

    return import_run_id, len(orders), execution_count, export_summary_csv()


def main() -> None:
    parser = argparse.ArgumentParser(description="Import saved Robinhood order JSON")
    parser.add_argument("json_file", type=Path)
    parser.add_argument("--account-number", required=True)
    parser.add_argument("--notes")
    args = parser.parse_args()

    import_run_id, order_count, execution_count, summary_path = import_file(
        args.json_file,
        args.account_number,
        args.notes,
    )
    print(f"Import run: {import_run_id}")
    print(f"Orders imported: {order_count}")
    print(f"Executions imported: {execution_count}")
    print(f"Summary CSV: {summary_path}")


if __name__ == "__main__":
    main()
