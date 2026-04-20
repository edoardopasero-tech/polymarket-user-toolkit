"""
check_deposit.py — Check the status of a Polygon USDC deposit from a tx hash.

Queries the public Polygon RPC for transaction and receipt data, compares
against current block height, and prints confirmation depth, gas used, and
decoded USDC amount if the transaction is a standard ERC-20 transfer.

This is the read-only diagnostic equivalent of asking "is my deposit through?".

Usage:
    python check_deposit.py <tx_hash>

Example:
    python check_deposit.py 0xabc123...
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

import httpx

# Public Polygon mainnet RPC endpoints. Tried in order until one responds.
# For heavy or production use, swap these for your own provider (Alchemy, Infura, QuickNode).
POLYGON_RPCS = [
    "https://polygon-rpc.com",
    "https://polygon.llamarpc.com",
    "https://polygon-bor-rpc.publicnode.com",
    "https://polygon-mainnet.public.blastapi.io",
]

# USDC.e (bridged) on Polygon. Most Polymarket deposits flow via this address.
USDC_POLYGON = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174".lower()

# ERC-20 Transfer(address,address,uint256) event topic
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


@dataclass
class DepositReport:
    tx_hash: str
    found: bool
    confirmations: int | None
    status_ok: bool | None
    from_addr: str | None
    to_addr: str | None
    usdc_amount: float | None
    block_number: int | None


def rpc(method: str, params: list, client: httpx.Client) -> dict:
    """Minimal JSON-RPC helper."""
    resp = client.post(
        POLYGON_RPC,
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        timeout=10.0,
    )
    resp.raise_for_status()
    payload = resp.json()
    if "error" in payload:
        raise RuntimeError(f"RPC error: {payload['error']}")
    return payload.get("result")


def decode_usdc_transfer(logs: list[dict]) -> tuple[str | None, str | None, float | None]:
    """If this tx contains a USDC Transfer log, decode (from, to, amount)."""
    for log in logs:
        if log.get("address", "").lower() != USDC_POLYGON:
            continue
        topics = log.get("topics", [])
        if not topics or topics[0].lower() != TRANSFER_TOPIC:
            continue
        # topics[1] = from (padded), topics[2] = to (padded)
        from_addr = "0x" + topics[1][-40:]
        to_addr = "0x" + topics[2][-40:]
        # data = amount (uint256, hex), USDC has 6 decimals
        amount_raw = int(log["data"], 16)
        amount = amount_raw / 1_000_000
        return from_addr, to_addr, amount
    return None, None, None


def inspect(tx_hash: str, client: httpx.Client) -> DepositReport:
    tx = rpc("eth_getTransactionByHash", [tx_hash], client)
    if tx is None:
        return DepositReport(tx_hash, False, None, None, None, None, None, None)

    receipt = rpc("eth_getTransactionReceipt", [tx_hash], client)
    head_hex = rpc("eth_blockNumber", [], client)

    head_block = int(head_hex, 16)
    tx_block = int(tx["blockNumber"], 16) if tx.get("blockNumber") else None
    confirmations = (head_block - tx_block) if tx_block is not None else 0

    if receipt is None:
        # Tx seen by RPC but not yet mined
        return DepositReport(tx_hash, True, 0, None, tx.get("from"), tx.get("to"), None, None)

    status_ok = int(receipt.get("status", "0x0"), 16) == 1
    from_addr, to_addr, amount = decode_usdc_transfer(receipt.get("logs", []))

    return DepositReport(
        tx_hash=tx_hash,
        found=True,
        confirmations=confirmations,
        status_ok=status_ok,
        from_addr=from_addr or tx.get("from"),
        to_addr=to_addr or tx.get("to"),
        usdc_amount=amount,
        block_number=tx_block,
    )


def print_report(r: DepositReport) -> None:
    print(f"Transaction: {r.tx_hash}\n")
    if not r.found:
        print("Status: NOT FOUND on Polygon.")
        print("Possible causes: wrong network (was this on Ethereum mainnet?), typo in hash, or tx dropped from mempool.")
        return

    if r.confirmations == 0 or r.block_number is None:
        print("Status: PENDING — transaction seen but not yet mined.")
        print("This is normal for the first 10–30 seconds. If stuck > 5 minutes, gas may be too low.")
        return

    status_label = "SUCCESS" if r.status_ok else "REVERTED"
    print(f"Status:        {status_label}")
    print(f"Block:         {r.block_number}")
    print(f"Confirmations: {r.confirmations}")
    print(f"From:          {r.from_addr or '—'}")
    print(f"To:            {r.to_addr or '—'}")

    if r.usdc_amount is not None:
        print(f"USDC amount:   {r.usdc_amount:,.2f} USDC")
    else:
        print("USDC amount:   — (no USDC Transfer event in this tx)")

    print()
    if r.status_ok and r.confirmations is not None:
        if r.confirmations < 20:
            print("Reminder: most bridges/exchanges wait 20–128 confirmations before crediting.")
        else:
            print("This tx has enough confirmations for most downstream services.")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python check_deposit.py <tx_hash>")
        return 1
    tx_hash = sys.argv[1].strip()
    if not tx_hash.startswith("0x") or len(tx_hash) != 66:
        print(f"Invalid tx hash format: {tx_hash}")
        return 2
    try:
        with httpx.Client() as client:
            report = inspect(tx_hash, client)
    except (httpx.HTTPError, RuntimeError) as e:
        print(f"Error talking to Polygon RPC: {e}")
        return 3
    print_report(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
