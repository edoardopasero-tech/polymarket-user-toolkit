# Example outputs

Real outputs captured while testing the scripts. Redacted where user-specific.

---

## market_lookup.py

```
$ python scripts/market_lookup.py will-the-fed-cut-rates-in-2026

Looking up event: will-the-fed-cut-rates-in-2026

Event: Will the Fed cut rates in 2026?
Event ends (UTC): 2026-12-31T23:59:59Z
Markets in event: 1

--- Market 1 ---
Question:          Will the Fed cut rates in 2026?
Slug:              will-the-fed-cut-rates-in-2026
Outcomes:          Yes, No
CLOB token IDs:    71321045679252..., 52114033214878...
End date (UTC):    2026-12-31T23:59:59Z
Resolution source: FOMC official announcements (federalreserve.gov)
Closed:            False
Archived:          False
```

---

## check_deposit.py

```
$ python scripts/check_deposit.py 0xabc...redacted

Transaction: 0xabc...redacted

Status:        SUCCESS
Block:         54321000
Confirmations: 245
From:          0xuser...redacted
To:            0x...usdc_contract
USDC amount:   100.00 USDC

This tx has enough confirmations for most downstream services.
```

---

## list_positions.py

```
$ python scripts/list_positions.py 0xYour...Address

Wallet: 0xYour...Address
Open positions: 3

Market                                          Outcome  Size       Avg    Cur    Value $   PnL $
------------------------------------------------------------------------------------------------
Will the Fed cut rates in 2026?                 Yes      200.00     0.580  0.640  128.00    +12.00
ETH price above $4000 on Dec 31?                No       150.00     0.450  0.510  76.50     +9.00
Super Bowl LIX winner                           Chiefs   50.00      0.400  0.380  19.00     -1.00

Total value: $223.50
Total P&L:   +$20.00
```

---

## resolution_status.py

```
$ python scripts/resolution_status.py us-election-2024

Event: 2024 US Presidential Election

Question:          Will Donald Trump win the 2024 US Presidential Election?
State:             RESOLVED
Winning outcome:   Yes
Resolution source: Electoral College results (archives.gov)
End date (UTC):    2024-11-05T23:59:59Z
```

---

## fee_estimator.py

```
$ python scripts/fee_estimator.py 71321045679252... buy 500

Token ID: 71321045679252...
Side:     BUY
Requested shares: 500.00

Top of book:      0.6400
Avg fill price:   0.6412
Levels consumed:  3
Filled:           500.00 shares
Slippage vs top:  +18.8 bps
Total notional:   $320.60

Note: Polymarket's trading fee is 0% on the book. The 'cost' of a trade
comes from the spread and from walking deeper levels on larger orders.
```
