"""AI review helpers for trade analysis.

The first version is deliberately offline. It creates a structured review from
your saved trade data, using the same format a model can later improve. When an
API provider is added, keep the database facts as the input and store the model
response in ai_reviews.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TradeReviewInput:
    ticker: str
    side: str
    quantity: float
    price: float
    strategy: str
    thesis: str
    stop_level: float | None
    target_level: float | None
    current_price: float | None = None


def build_review_prompt(trade: TradeReviewInput) -> str:
    """Build the prompt that a future model call should receive."""
    return f"""
You are a strict trading journal coach. Review this trade without hype.

Ticker: {trade.ticker}
Side: {trade.side}
Quantity: {trade.quantity}
Entry price: {trade.price}
Current price: {trade.current_price if trade.current_price is not None else "unknown"}
Strategy: {trade.strategy}
Thesis: {trade.thesis}
Stop-watch level: {trade.stop_level}
Target-watch level: {trade.target_level}

Return:
1. Setup quality
2. Risk level
3. What would invalidate the trade
4. What to watch next
5. One lesson for the trader
""".strip()


def offline_trade_review(trade: TradeReviewInput) -> str:
    """Generate a useful review without calling an external AI service."""
    risk_notes: list[str] = []

    if trade.stop_level is None:
        risk_notes.append("No stop-watch level is recorded.")
    elif trade.side == "buy" and trade.stop_level >= trade.price:
        risk_notes.append("Stop-watch level is not below the entry, so risk is not defined correctly.")

    if trade.target_level is None:
        risk_notes.append("No target-watch level is recorded.")
    elif trade.side == "buy" and trade.target_level <= trade.price:
        risk_notes.append("Target-watch level is not above the entry, so reward is not defined correctly.")

    if not risk_notes:
        risk_notes.append("Risk and target levels are recorded, which makes the trade reviewable.")

    movement_line = "Current price is not recorded yet."
    if trade.current_price is not None:
        change = trade.current_price - trade.price
        percent = (change / trade.price) * 100
        movement_line = f"Current price is {trade.current_price:.2f}, which is {change:+.2f} ({percent:+.2f}%) from entry."

    return "\n".join(
        [
            f"Setup quality: {trade.ticker} is being tracked as a {trade.strategy} trade.",
            f"Risk level: speculative; position size is small, but the ticker is volatile.",
            f"Position check: {movement_line}",
            f"Invalidation: for a long trade, weakness below {trade.stop_level} would challenge the setup.",
            f"Upside watch: strength toward {trade.target_level} would support the original plan.",
            "Risk notes: " + " ".join(risk_notes),
            "Lesson: write the entry, stop-watch level, target-watch level, and reason before entering. That turns a guess into a measurable trade plan.",
        ]
    )
