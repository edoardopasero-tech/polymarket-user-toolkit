"""
fee_estimator.py — Estimate the effective cost of a trade on Polymarket.

This script calculates the effective slippage on a market buy/sell by walking
the live orderbook from the CLOB API. Polymarket itself charges 0% trading fees
(as of writing) — the real "cost" for a user comes from the bid/ask spread and
from how deep their order walks the book. This tool surfaces both.

Usage:
    python fee_estimator.py <clob_token_id> <side> <shares>

    side = buy | sell
    shares = number of outcome shares you want to transact

Example:
    python fee_estimator.py 71321045679252...  buy 500
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

import httpx

CLOB_BOOK_URL = "https://clob.polymarket.com/book"


@dataclass
class FillEstimate:
    filled_shares: float
    avg_price: float
    top_of_book_price: float
    slippage_bps: float  # basis points vs top of book
    walked_levels: int
    unfilled_shares: float


def fetch_book(token_id: str, client: httpx.Client) -> dict:
    resp = client.get(CLOB_BOOK_URL, params={"token_id": token_id}, timeout=10.0)
    resp.raise_for_status()
    return resp.json()


def walk_book(levels: list[dict], shares_wanted: float) -> FillEstimate:
    """
    Walk the book to fill `shares_wanted`. Each level is {price, size}.
    For a BUY, levels should be ASKS sorted ascending by price.
    For a SELL, levels should be BIDS sorted descending by price.
    """
    if not levels:
        return FillEstimate(0, 0, 0, 0, 0, shares_wanted)

    top_price = float(levels[0]["price"])
    filled = 0.0
    cost = 0.0
    walked = 0

    for level in levels:
        price = float(level["price"])
        size = float(level["size"])
        if filled >= shares_wanted:
            break
        remaining = shares_wanted - filled
        take = min(size, remaining)
        filled += take
        cost += take * price
        walked += 1

    unfilled = max(0.0, shares_wanted - filled)
    avg_price = (cost / filled) if filled > 0 else 0
    slippage = ((avg_price - top_price) / top_price * 10_000) if top_price > 0 else 0
    # For sells, slippage is negative (worse) vs top — take abs for display
    return FillEstimate(
        filled_shares=filled,
        avg_price=avg_price,
        top_of_book_price=top_price,
        slippage_bps=slippage,
        walked_levels=walked,
        unfilled_shares=unfilled,
    )


def main() -> int:
    if len(sys.argv) != 4:
        print("Usage: python fee_estimator.py <clob_token_id> <buy|sell> <shares>")
        return 1

    token_id, side, shares_str = sys.argv[1], sys.argv[2].lower(), sys.argv[3]
    if side not in {"buy", "sell"}:
        print("Side must be 'buy' or 'sell'")
        return 2
    try:
        shares = float(shares_str)
    except ValueError:
        print(f"Shares must be numeric, got: {shares_str}")
        return 2
    if shares <= 0:
        print("Shares must be positive.")
        return 2

    try:
        with httpx.Client() as client:
            book = fetch_book(token_id, client)
    except httpx.HTTPError as e:
        print(f"Error fetching orderbook: {e}")
        return 3

    # CLOB returns 'bids' and 'asks'. For a BUY we consume asks (ascending).
    if side == "buy":
        asks = sorted(book.get("asks", []), key=lambda x: float(x["price"]))
        est = walk_book(asks, shares)
        side_label = "BUY"
    else:
        bids = sorted(book.get("bids", []), key=lambda x: -float(x["price"]))
        est = walk_book(bids, shares)
        side_label = "SELL"

    print(f"Token ID: {token_id}")
    print(f"Side:     {side_label}")
    print(f"Requested shares: {shares:,.2f}\n")
    print(f"Top of book:      {est.top_of_book_price:.4f}")
    print(f"Avg fill price:   {est.avg_price:.4f}")
    print(f"Levels consumed:  {est.walked_levels}")
    print(f"Filled:           {est.filled_shares:,.2f} shares")
    if est.unfilled_shares > 0:
        print(f"Unfilled:         {est.unfilled_shares:,.2f} shares (orderbook too thin)")
    print(f"Slippage vs top:  {est.slippage_bps:+.1f} bps")
    if est.filled_shares > 0:
        total_cost = est.filled_shares * est.avg_price
        print(f"Total notional:   ${total_cost:,.2f}")

    print()
    print("Note: Polymarket's trading fee is 0% on the book. The 'cost' of a trade")
    print("comes from the spread and from walking deeper levels on larger orders.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
