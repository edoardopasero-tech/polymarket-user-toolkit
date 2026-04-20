"""
list_positions.py — List a wallet's open Polymarket positions.

Queries Polymarket's public data-api for the position list of a given wallet,
then enriches with current mark price via Gamma API. Useful when a user asks
"what do I have open" and the UI is slow or stuck.

Usage:
    python list_positions.py <wallet_address>

Example:
    python list_positions.py 0xYourWalletAddress
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

import httpx

DATA_API = "https://data-api.polymarket.com"


@dataclass
class Position:
    market_question: str
    outcome: str
    size: float
    avg_price: float
    cur_price: float
    pnl: float
    value: float


def fetch_positions(wallet: str, client: httpx.Client) -> list[dict]:
    """Fetch raw position list for a wallet."""
    resp = client.get(
        f"{DATA_API}/positions",
        params={"user": wallet, "sizeThreshold": 0.01},
        timeout=15.0,
    )
    resp.raise_for_status()
    return resp.json() or []


def to_position(raw: dict) -> Position:
    """Normalize a raw position record into a Position dataclass."""
    size = float(raw.get("size", 0))
    avg = float(raw.get("avgPrice", 0))
    cur = float(raw.get("curPrice", 0))
    return Position(
        market_question=raw.get("title", "—"),
        outcome=raw.get("outcome", "—"),
        size=size,
        avg_price=avg,
        cur_price=cur,
        pnl=float(raw.get("cashPnl", (cur - avg) * size)),
        value=size * cur,
    )


def format_table(positions: list[Position]) -> str:
    if not positions:
        return "No open positions found."

    rows = [
        ("Market", "Outcome", "Size", "Avg", "Cur", "Value $", "PnL $"),
        *[
            (
                p.market_question[:48] + ("…" if len(p.market_question) > 48 else ""),
                p.outcome,
                f"{p.size:,.2f}",
                f"{p.avg_price:.3f}",
                f"{p.cur_price:.3f}",
                f"{p.value:,.2f}",
                f"{p.pnl:+,.2f}",
            )
            for p in positions
        ],
    ]
    widths = [max(len(str(r[i])) for r in rows) for i in range(len(rows[0]))]
    lines = []
    for i, row in enumerate(rows):
        line = "  ".join(str(c).ljust(widths[j]) for j, c in enumerate(row))
        lines.append(line)
        if i == 0:
            lines.append("-" * len(line))
    return "\n".join(lines)


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python list_positions.py <wallet_address>")
        return 1

    wallet = sys.argv[1].strip()
    if not wallet.startswith("0x") or len(wallet) != 42:
        print(f"Invalid wallet address format: {wallet}")
        return 2

    try:
        with httpx.Client() as client:
            raw = fetch_positions(wallet, client)
    except httpx.HTTPError as e:
        print(f"HTTP error: {e}")
        return 3

    positions = [to_position(r) for r in raw]
    print(f"Wallet: {wallet}")
    print(f"Open positions: {len(positions)}\n")
    print(format_table(positions))

    if positions:
        total_value = sum(p.value for p in positions)
        total_pnl = sum(p.pnl for p in positions)
        print(f"\nTotal value: ${total_value:,.2f}")
        print(f"Total P&L:   ${total_pnl:+,.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
