# polymarket-user-toolkit

Small utilities for Polymarket users who need answers the web UI doesn't surface quickly.

Built while using Polymarket as a power user. These are the kinds of questions I've seen come up again and again — in support channels, Discord, and my own debugging sessions — so I wrote small focused scripts that answer them.

Nothing fancy. Just readable Python that hits the public APIs (CLOB, Gamma) and on-chain data (Polygonscan) and prints what you'd want to know.

## What's in here

| Script | What it answers |
|---|---|
| [`check_deposit.py`](scripts/check_deposit.py) | Given a Polygon tx hash, is my USDC deposit confirmed? How many blocks deep? |
| [`market_lookup.py`](scripts/market_lookup.py) | Given a Polymarket event slug or URL, show the full market metadata (outcomes, tokens, end date, resolution source). |
| [`list_positions.py`](scripts/list_positions.py) | Given a wallet address, list open positions and their current mark. |
| [`resolution_status.py`](scripts/resolution_status.py) | Is this market resolved, pending, or in UMA dispute? When does the dispute window close? |
| [`fee_estimator.py`](scripts/fee_estimator.py) | Estimate the effective fee on a trade given size, price, and market liquidity. |

Each script is self-contained and runs from the command line. No config, no accounts, read-only against public endpoints.

## Install

```bash
git clone https://github.com/edoardopasero-tech/polymarket-user-toolkit.git
cd polymarket-user-toolkit
pip install -r requirements.txt
```

Python 3.10+.

## Usage

Examples for each script are at the top of the file and in [`examples/`](examples/).

Quick demo:

```bash
python scripts/market_lookup.py will-the-fed-cut-rates-in-2026
python scripts/check_deposit.py 0xabc123...
python scripts/list_positions.py 0xYourWalletAddress
```

## Why this exists

Polymarket's web UI is good at showing you live markets. It's less good at answering questions like *"why is my deposit still pending"* or *"what does this market actually resolve to"* without a few clicks and some knowledge of where to look. These scripts flatten that.

They're written to be readable — if you want to understand how the CLOB API or Gamma API actually work, you can read 50 lines of Python and see it.

## Disclaimer

Not affiliated with Polymarket. Read-only utilities. No keys required, no trades executed.

## License

MIT. See [LICENSE](LICENSE).
