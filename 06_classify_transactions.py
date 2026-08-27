"""
06_classify_transactions.py  —  Q1 2026 filter + function-selector classification

FIXED: Q1_START/Q1_END now computed at runtime via datetime(...).timestamp()
instead of hardcoded epoch literals. The previous hardcoded values were off
by exactly one year (resolved to Jan-Mar 2025, not 2026). See 05c for the
verification detail. Prints resolved dates at runtime as a standing check.

Classification logic:
  oracle_independent  = transactions whose function does NOT read oracle state
                        (standard ERC-20 transfers, admin ops, allowance changes)
  oracle_dependent    = transactions whose function reads NAV / price oracle state
                        (mint with NAV gate, redeem, rebase, Chainlink reads)
  unclassified        = selector not in either list -> counted separately

Run from: scripts/
Input:    ../data/raw/transactions/*.json
Output:   ../data/processed/classified_transactions.csv
"""

import os, json
import pandas as pd
from datetime import datetime, timezone

# ── Q1 2026 window — computed at runtime, never hardcoded as raw epoch ints ──
Q1_START = int(datetime(2026, 1, 1,  0,  0,  0, tzinfo=timezone.utc).timestamp())
Q1_END   = int(datetime(2026, 3, 31, 23, 59, 59, tzinfo=timezone.utc).timestamp())

# ── Oracle-INDEPENDENT selectors ─────────────────────────────────────────────
ORACLE_INDEPENDENT = {
    "a9059cbb",  # transfer(address,uint256)
    "23b872dd",  # transferFrom(address,address,uint256)
    "095ea7b3",  # approve(address,uint256)
    "39509351",  # increaseAllowance(address,uint256)
    "a457c2d7",  # decreaseAllowance(address,uint256)
    "8456cb59",  # pause()
    "3f4ba83a",  # unpause()
    "f2fde38b",  # transferOwnership(address)
    "715018a6",  # renounceOwnership()
    "2f2ff15d",  # grantRole(bytes32,address)
    "d547741f",  # revokeRole(bytes32,address)
    "36568abe",  # renounceRole(bytes32,address)
    "8da5cb5b",  # owner()
    "5c975abb",  # paused()
    "01ffc9a7",  # supportsInterface(bytes4)
    "3659cfe6",  # upgradeTo(address)
    "4f1ef286",  # upgradeToAndCall(address,bytes)
    "8f283970",  # changeAdmin(address)
    "f851a440",  # admin()
    "5c60da1b",  # implementation()
    "e1f21c67",  # addToWhitelist(address)
    "33ab0ba3",  # removeFromWhitelist(address)
    "7d7c5a44",  # setWhitelisted(address,bool)
    "d505accf",  # permit(address,address,uint256,uint256,uint8,bytes32,bytes32)
}

# ── Oracle-DEPENDENT selectors ────────────────────────────────────────────────
ORACLE_DEPENDENT = {
    "40c10f19",  # mint(address,uint256)
    "a0712d68",  # mint(uint256)
    "9dc29fac",  # burn(address,uint256)
    "42966c68",  # burn(uint256)
    "4e6ec247",  # mint(address,uint256,uint256)
    "6e553f65",  # deposit(uint256,address)
    "b460af94",  # withdraw(uint256,address,address)
    "ba087652",  # redeem(uint256,address,address)
    "d0e30db0",  # deposit() [payable]
    "2e1a7d4d",  # withdraw(uint256)
    "50d25bcd",  # latestAnswer()
    "feaf968c",  # latestRoundData()
    "8205bf6a",  # latestTimestamp()
    "9a6fc8f5",  # getRoundData(uint80)
    "b5ab58dc",  # getAnswer(uint256)
    "668a0f02",  # latestRound()
    "1a93d1c3",  # updateExchangeRate(uint256)
    "1e9a6950",  # setPrice(uint256)
    "4c0a3d5c",  # updatePrice(uint256)
    "202ee0ed",  # submit(uint256)
    "c9807539",  # submitRoundData(...)
    "8f2a0bb0",  # requestNewRound()
    "2b3d3c7b",  # rebase()
    "5a3b7e42",  # accrueInterest()
    "9b19251a",  # distributeYield()
    "f340fa01",  # subscribe(address) — Superstate USTB
    "e449dfe4",  # redeem(uint256,address)
    "d1f57894",  # drawdown(uint256)
    "4e8d3b59",  # makePayment(uint256)
    "1e22b231",  # assessPool()
}


def classify(selector: str) -> str:
    s = selector.lower()
    if s in ORACLE_INDEPENDENT:
        return "oracle_independent"
    if s in ORACLE_DEPENDENT:
        return "oracle_dependent"
    return "unclassified"


def main():
    print(f"Q1 2026 window (computed at runtime):")
    print(f"  START: {Q1_START} -> {datetime.fromtimestamp(Q1_START, tz=timezone.utc)}")
    print(f"  END:   {Q1_END}   -> {datetime.fromtimestamp(Q1_END, tz=timezone.utc)}\n")

    tx_dir  = "../data/raw/transactions"
    out_dir = "../data/processed"
    os.makedirs(out_dir, exist_ok=True)

    all_rows = []

    json_files = sorted(f for f in os.listdir(tx_dir) if f.endswith(".json"))
    if not json_files:
        print(f"No transaction JSON files in {tx_dir}")
        return

    for fname in json_files:
        pid  = fname.replace(".json", "")
        path = os.path.join(tx_dir, fname)

        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)

        raw = data.get("result", [])
        if not isinstance(raw, list):
            print(f"  {pid:<8} — no result list (status={data.get('status')})")
            continue

        q1_txs = [
            tx for tx in raw
            if isinstance(tx, dict)
            and Q1_START <= int(tx.get("timeStamp", 0)) <= Q1_END
        ]

        if not q1_txs:
            print(f"  {pid:<8} — 0 Q1 2026 txs (raw total: {len(raw)})")
            continue

        for tx in q1_txs:
            inp      = tx.get("input", "0x") or "0x"
            selector = inp[2:10].lower() if len(inp) >= 10 else "00000000"
            label    = classify(selector)
            all_rows.append({
                "protocol":    pid,
                "hash":        tx.get("hash", ""),
                "timestamp":   int(tx.get("timeStamp", 0)),
                "blockNumber": int(tx.get("blockNumber", 0)),
                "selector":    selector,
                "label":       label,
                "value_eth":   int(tx.get("value", 0)) / 1e18,
                "gasUsed":     int(tx.get("gasUsed", 0)),
            })

        proto_rows = [r for r in all_rows if r["protocol"] == pid]
        n     = len(proto_rows)
        n_dep = sum(1 for r in proto_rows if r["label"] == "oracle_dependent")
        n_ind = sum(1 for r in proto_rows if r["label"] == "oracle_independent")
        n_unc = n - n_dep - n_ind
        cr    = round((n_dep + n_ind) / n, 4) if n > 0 else 0.0
        print(f"  {pid:<8} — {n:>6} Q1 txs  "
              f"dep={n_dep:<6} indep={n_ind:<6} uncl={n_unc:<6}  CR={cr:.3f}")

    out = os.path.join(out_dir, "classified_transactions.csv")

    if not all_rows:
        print("\n" + "!" * 70)
        print("WARNING: 0 Q1 2026 transactions found across ALL protocols.")
        print("This almost always means the raw JSON files in data/raw/transactions/")
        print("do not actually contain Q1 2026 data (wrong date window at download time,")
        print("or 05c was not re-run after being corrected).")
        print(f"Writing an EMPTY {out} now, so step 07 cannot silently reuse a stale file.")
        print("!" * 70 + "\n")
        pd.DataFrame(columns=[
            "protocol", "hash", "timestamp", "blockNumber",
            "selector", "label", "value_eth", "gasUsed",
        ]).to_csv(out, index=False)
        return

    df = pd.DataFrame(all_rows)
    df.to_csv(out, index=False)
    print(f"\nSaved {len(df):,} rows -> {out}")


if __name__ == "__main__":
    main()
