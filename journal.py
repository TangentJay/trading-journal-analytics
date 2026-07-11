"""Command-line interface for the local trading journal."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone

from ai_review import TradeReviewInput, build_review_prompt, offline_trade_review
from database import execute, fetch_all, fetch_one, initialize_database


QUBT_ORDER_ID = "6a208980-884f-47dd-9a96-9ed5d1f28c05"


def utc_now() -> str:
    """Return a timezone-aware UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def seed_qubt_trade() -> None:
    """Insert the QUBT trade and watchlist record from the Robinhood session.

    Beginner explanation:
    This is seed data. Seed data is starter data that makes an empty project
    immediately useful. Here, it records the real QUBT trade we placed and the
    risk levels we discussed.
    """
    initialize_database()

    existing = fetch_one("SELECT id FROM trades WHERE broker_order_id = ?", (QUBT_ORDER_ID,))
    if existing is None:
        trade_id = execute(
            """
            INSERT INTO trades (
                broker_order_id, ticker, side, quantity, price, fees, status,
                strategy, thesis, stop_level, target_level, opened_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                QUBT_ORDER_ID,
                "QUBT",
                "buy",
                1,
                11.10,
                0,
                "filled",
                "swing trade / volatility setup",
                "One-month volatility setup with support watched near 11.00-11.20.",
                10.90,
                12.00,
                "2026-06-03T20:15:05Z",
            ),
        )
        execute(
            "INSERT INTO trade_notes (trade_id, note_type, note) VALUES (?, ?, ?)",
            (
                trade_id,
                "plan",
                "Entry filled at 11.10. Watch 10.90 as downside alert and 12.00 as upside alert.",
            ),
        )

    execute(
        """
        INSERT INTO watchlist (
            ticker, theme, reason, support_level, resistance_level, alert_down, alert_up
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(ticker) DO UPDATE SET
            theme = excluded.theme,
            reason = excluded.reason,
            support_level = excluded.support_level,
            resistance_level = excluded.resistance_level,
            alert_down = excluded.alert_down,
            alert_up = excluded.alert_up,
            active = 1
        """,
        (
            "QUBT",
            "Quantum computing / volatile tech",
            "Selected from a high-volatility AI/tech watchlist for a small-account swing setup.",
            11.00,
            12.00,
            10.90,
            12.00,
        ),
    )


def add_snapshot(ticker: str, price: float, bid: float | None, ask: float | None, source: str) -> None:
    """Save one observed price point for a ticker.

    Technical term:
    A price snapshot is a point-in-time observation. It is not a full candle.
    A candle usually needs open, high, low, close, volume, and a time interval.
    """
    initialize_database()
    execute(
        """
        INSERT INTO price_snapshots (ticker, price, bid, ask, source, captured_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (ticker.upper(), price, bid, ask, source, utc_now()),
    )


def show_summary() -> None:
    """Print current trades, watchlist, and latest snapshots."""
    initialize_database()
    trades = fetch_all("SELECT * FROM trades ORDER BY opened_at DESC")
    watchlist = fetch_all("SELECT * FROM watchlist WHERE active = 1 ORDER BY ticker")

    print("Open / recent trades")
    print("--------------------")
    if not trades:
        print("No trades recorded yet.")
    for trade in trades:
        print(
            f"{trade['id']}: {trade['ticker']} {trade['side']} "
            f"{trade['quantity']} @ {trade['price']:.2f} | {trade['status']} | {trade['strategy']}"
        )

    print()
    print("Active watchlist")
    print("----------------")
    if not watchlist:
        print("No watchlist records yet.")
    for item in watchlist:
        print(
            f"{item['ticker']}: support {item['support_level']} | "
            f"alert down {item['alert_down']} | alert up {item['alert_up']} | {item['theme']}"
        )


def review_trade(trade_id: int, current_price: float | None) -> None:
    """Create and store an offline AI-style review for one trade.

    Design reason:
    The app stores the generated review in the database instead of only printing
    it. That gives you history: you can later compare what the AI coach said at
    entry, during the trade, and after exit.
    """
    initialize_database()
    trade = fetch_one("SELECT * FROM trades WHERE id = ?", (trade_id,))
    if trade is None:
        raise SystemExit(f"No trade found with id {trade_id}.")

    review_input = TradeReviewInput(
        ticker=trade["ticker"],
        side=trade["side"],
        quantity=float(trade["quantity"]),
        price=float(trade["price"]),
        strategy=trade["strategy"] or "unspecified",
        thesis=trade["thesis"] or "No thesis recorded.",
        stop_level=trade["stop_level"],
        target_level=trade["target_level"],
        current_price=current_price,
    )
    prompt = build_review_prompt(review_input)
    response = offline_trade_review(review_input)
    execute(
        """
        INSERT INTO ai_reviews (trade_id, ticker, review_type, prompt, response, model)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (trade_id, trade["ticker"], "offline_trade_review", prompt, response, "offline-rules-v1"),
    )
    print(response)


def main() -> None:
    # argparse is Python's standard command-line parser.
    # It turns a command like:
    #   python journal.py review 1 --current-price 11.16
    # into structured values the program can use safely.
    parser = argparse.ArgumentParser(description="Local trading journal")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="Create database tables")
    subparsers.add_parser("seed-qubt", help="Add the QUBT trade from the Robinhood session")
    subparsers.add_parser("summary", help="Show trades and active watchlist")

    snapshot_parser = subparsers.add_parser("snapshot", help="Save a manual price snapshot")
    snapshot_parser.add_argument("ticker")
    snapshot_parser.add_argument("price", type=float)
    snapshot_parser.add_argument("--bid", type=float)
    snapshot_parser.add_argument("--ask", type=float)
    snapshot_parser.add_argument("--source", default="manual")

    review_parser = subparsers.add_parser("review", help="Generate an AI-style trade review")
    review_parser.add_argument("trade_id", type=int)
    review_parser.add_argument("--current-price", type=float)

    args = parser.parse_args()

    if args.command == "init":
        initialize_database()
        print("Database initialized.")
    elif args.command == "seed-qubt":
        seed_qubt_trade()
        print("QUBT trade and watchlist record saved.")
    elif args.command == "summary":
        show_summary()
    elif args.command == "snapshot":
        add_snapshot(args.ticker, args.price, args.bid, args.ask, args.source)
        print(f"Saved {args.ticker.upper()} snapshot.")
    elif args.command == "review":
        review_trade(args.trade_id, args.current_price)


if __name__ == "__main__":
    main()
