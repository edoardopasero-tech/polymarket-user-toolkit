"""
market_lookup.py — Fetch full market metadata from Polymarket's Gamma API.

Given an event slug (or full Polymarket URL), prints the market details most
often needed when debugging a user issue: outcomes, CLOB token IDs, end date,
resolution source, and resolution status.

Usage:
    python market_lookup.py <slug-or-url>

Examples:
    python market_lookup.py will-the-fed-cut-rates-in-2026
    python market_lookup.py https://polymarket.com/event/will-the-fed-cut-rates-in-2026
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx

GAMMA_EVENTS_URL = "https://gamma-api.polymarket.com/events"


@dataclass
class MarketSummary:
    question: str
    slug: str
    outcomes: list[str]
    clob_token_ids: list[str]
    end_date_iso: str | None
    resolution_source: str | None
    closed: bool
    archived: bool

    def pretty(self) -> str:
        lines = [
            f"Question:          {self.question}",
            f"Slug:              {self.slug}",
            f"Outcomes:          {', '.join(self.outcomes)}",
            f"CLOB token IDs:    {', '.join(self.clob_token_ids)}",
            f"End date (UTC):    {self.end_date_iso or '—'}",
            f"Resolution source: {self.resolution_source or '—'}",
            f"Closed:            {self.closed}",
            f"Archived:          {self.archived}",
        ]
        return "\n".join(lines)


def extract_slug(arg: str) -> str:
    """Accept either a bare slug or a full polymarket.com URL."""
    arg = arg.strip().rstrip("/")
    if "polymarket.com" in arg:
        # URL form: .../event/<slug> or .../event/<slug>/<market>
        parts = arg.split("/event/", 1)
        if len(parts) == 2:
            return parts[1].split("/")[0]
    return arg


def fetch_event(slug: str, client: httpx.Client) -> dict[str, Any]:
    """Fetch event payload from Gamma API by slug."""
    resp = client.get(GAMMA_EVENTS_URL, params={"slug": slug}, timeout=10.0)
    resp.raise_for_status()
    events = resp.json()
    if not events:
        raise LookupError(f"No event found for slug '{slug}'")
    return events[0]


def summarize_markets(event: dict[str, Any]) -> list[MarketSummary]:
    """Extract a MarketSummary for each market inside the event."""
    summaries: list[MarketSummary] = []
    for market in event.get("markets", []):
        # clobTokenIds is stored as a JSON string in Gamma — parse it
        raw_tokens = market.get("clobTokenIds", "[]")
        try:
            token_ids = json.loads(raw_tokens) if isinstance(raw_tokens, str) else raw_tokens
        except json.JSONDecodeError:
            token_ids = []

        raw_outcomes = market.get("outcomes", "[]")
        try:
            outcomes = json.loads(raw_outcomes) if isinstance(raw_outcomes, str) else raw_outcomes
        except json.JSONDecodeError:
            outcomes = []

        summaries.append(
            MarketSummary(
                question=market.get("question", "—"),
                slug=market.get("slug", "—"),
                outcomes=outcomes,
                clob_token_ids=token_ids,
                end_date_iso=market.get("endDate"),
                resolution_source=market.get("resolutionSource"),
                closed=bool(market.get("closed", False)),
                archived=bool(market.get("archived", False)),
            )
        )
    return summaries


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python market_lookup.py <slug-or-url>")
        return 1

    slug = extract_slug(sys.argv[1])
    print(f"Looking up event: {slug}\n")

    try:
        with httpx.Client() as client:
            event = fetch_event(slug, client)
    except LookupError as e:
        print(f"Error: {e}")
        return 2
    except httpx.HTTPError as e:
        print(f"HTTP error: {e}")
        return 3

    print(f"Event: {event.get('title', '—')}")
    print(f"Event ends (UTC): {event.get('endDate', '—')}")
    print(f"Markets in event: {len(event.get('markets', []))}\n")

    for i, summary in enumerate(summarize_markets(event), start=1):
        print(f"--- Market {i} ---")
        print(summary.pretty())
        print()

    # Friendly hint if the event has ended
    end_iso = event.get("endDate")
    if end_iso:
        try:
            end_dt = datetime.fromisoformat(end_iso.replace("Z", "+00:00"))
            if end_dt < datetime.now(timezone.utc):
                print("Note: this event's end date is in the past — resolution may already be final.")
        except ValueError:
            pass

    return 0


if __name__ == "__main__":
    sys.exit(main())
