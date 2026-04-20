"""
resolution_status.py — Determine the resolution status of a Polymarket market.

Given an event slug, inspects each underlying market and classifies its
resolution state: OPEN, CLOSED (awaiting resolution), RESOLVED, or DISPUTED.
Also prints the resolution source (UMA, oracle, manual) where available.

Usage:
    python resolution_status.py <slug-or-url>

Example:
    python resolution_status.py will-the-fed-cut-rates-in-2026
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx

GAMMA_EVENTS_URL = "https://gamma-api.polymarket.com/events"


@dataclass
class Status:
    question: str
    state: str            # OPEN / CLOSED / RESOLVED / DISPUTED
    winning_outcome: str | None
    resolution_source: str | None
    end_date_iso: str | None
    notes: list[str]


def classify(market: dict) -> Status:
    closed = bool(market.get("closed"))
    accepting = bool(market.get("acceptingOrders", True))
    umaStatus = market.get("umaResolutionStatus") or market.get("umaStatus")
    outcomes_raw = market.get("outcomes", "[]")
    try:
        outcomes = json.loads(outcomes_raw) if isinstance(outcomes_raw, str) else outcomes_raw
    except json.JSONDecodeError:
        outcomes = []

    prices_raw = market.get("outcomePrices", "[]")
    try:
        prices = json.loads(prices_raw) if isinstance(prices_raw, str) else prices_raw
        prices = [float(p) for p in prices]
    except (json.JSONDecodeError, ValueError):
        prices = []

    winning = None
    if prices and outcomes and len(prices) == len(outcomes):
        # Resolved markets have exactly one outcome at 1.0
        max_p = max(prices)
        if max_p >= 0.999:
            winning = outcomes[prices.index(max_p)]

    notes: list[str] = []
    if umaStatus:
        notes.append(f"UMA status: {umaStatus}")

    if winning is not None:
        state = "RESOLVED"
    elif umaStatus and str(umaStatus).lower() in {"disputed", "proposed"}:
        state = "DISPUTED"
        notes.append("Market is in UMA dispute/proposal window — resolution pending.")
    elif closed or not accepting:
        state = "CLOSED"
        notes.append("Trading closed; awaiting resolution.")
    else:
        state = "OPEN"

    return Status(
        question=market.get("question", "—"),
        state=state,
        winning_outcome=winning,
        resolution_source=market.get("resolutionSource"),
        end_date_iso=market.get("endDate"),
        notes=notes,
    )


def extract_slug(arg: str) -> str:
    arg = arg.strip().rstrip("/")
    if "polymarket.com" in arg:
        parts = arg.split("/event/", 1)
        if len(parts) == 2:
            return parts[1].split("/")[0]
    return arg


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python resolution_status.py <slug-or-url>")
        return 1

    slug = extract_slug(sys.argv[1])
    try:
        with httpx.Client() as client:
            resp = client.get(GAMMA_EVENTS_URL, params={"slug": slug}, timeout=10.0)
            resp.raise_for_status()
            events = resp.json()
    except httpx.HTTPError as e:
        print(f"HTTP error: {e}")
        return 3

    if not events:
        print(f"No event found for slug '{slug}'")
        return 2

    event = events[0]
    print(f"Event: {event.get('title', '—')}\n")

    now = datetime.now(timezone.utc)
    for market in event.get("markets", []):
        s = classify(market)
        print(f"Question:          {s.question}")
        print(f"State:             {s.state}")
        if s.winning_outcome:
            print(f"Winning outcome:   {s.winning_outcome}")
        print(f"Resolution source: {s.resolution_source or '—'}")
        print(f"End date (UTC):    {s.end_date_iso or '—'}")

        if s.end_date_iso:
            try:
                end_dt = datetime.fromisoformat(s.end_date_iso.replace("Z", "+00:00"))
                if end_dt < now and s.state == "OPEN":
                    print("Note: end date is past but market still OPEN — possibly awaiting oracle trigger.")
            except ValueError:
                pass

        for note in s.notes:
            print(f"- {note}")
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
