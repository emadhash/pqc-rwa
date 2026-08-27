"""
05c_download_all_q1.py
Universal block-range, fully-paginated Q1 2026 downloader for ALL protocols
in data/protocols.csv.

FIXED: Q1_START/Q1_END are now computed at runtime via datetime(...).timestamp()
instead of hardcoded epoch literals. The previous hardcoded values
(1735689600 / 1743379199) were off by exactly one year — they resolved to
Jan-Mar 2025, not Jan-Mar 2026. Verified against an independent anchor
(Ethereum block 25,000,000 finalized May 1, 2026): the erroneous block
range (21.5M-22.2M) was ~365 days too early relative to the correct
range (~24.1M-24.8M) for Q1 2026.

This script prints the resolved calendar dates at runtime specifically
so a wrong-year bug like this is immediately visible, not silent.

Run from: scripts/
Then:     cd .. && python run_pipeline.py --from 6
"""

import os, sys, json, time, re, requests
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))
API_KEY = os.getenv("ETHERSCAN_API_KEY", "")
if not API_KEY:
    print("ERROR: ETHERSCAN_API_KEY not set in .env")
    sys.exit(1)

BASE = "https://api.etherscan.io/v2/api"

# ── Q1 2026 window — computed at runtime, never hardcoded as raw epoch ints ──
Q1_START = int(datetime(2026, 1, 1,  0,  0,  0, tzinfo=timezone.utc).timestamp())
Q1_END   = int(datetime(2026, 3, 31, 23, 59, 59, tzinfo=timezone.utc).timestamp())

PROTOCOLS_CSV = "../data/protocols.csv"
OUTDIR = "../data/raw/transactions"
os.makedirs(OUTDIR, exist_ok=True)

PLACEHOLDER_RE = re.compile(r"^0x0+$")


def is_placeholder(addr: str) -> bool:
    if not isinstance(addr, str) or not addr.startswith("0x"):
        return True
    if PLACEHOLDER_RE.match(addr):
        return True
    return False


def block_at(ts, closest="before"):
    r = requests.get(BASE, params={
        "chainid": 1, "module": "block", "action": "getblocknobytime",
        "timestamp": ts, "closest": closest, "apikey": API_KEY,
    }, timeout=20)
    d = r.json()
    if d.get("status") == "1":
        return int(d["result"])
    raise RuntimeError(f"block lookup failed: {d}")


def fetch_range(address, start_block, end_block):
    all_txs, page = [], 1
    while True:
        r = requests.get(BASE, params={
            "chainid": 1, "module": "account", "action": "txlist",
            "address": address, "startblock": start_block,
            "endblock": end_block, "page": page,
            "offset": 10000, "sort": "asc", "apikey": API_KEY,
        }, timeout=30)
        try:
            d = r.json()
        except Exception as e:
            print(f"    Warning: bad response ({e})")
            break
        if d.get("status") != "1":
            msg = str(d.get("result", d.get("message", "")))
            if "No transactions" in msg:
                break
            print(f"    Warning: {d.get('message')} — {msg[:80]}")
            if page > 1:
                print(f"    NOTE: capped at {len(all_txs)} txs — free-tier API "
                      f"limits page*offset <= 10000. True count may be higher. "
                      f"Split into sub-ranges to get the rest.")
            break
        batch = d["result"]
        if not isinstance(batch, list):
            break
        all_txs.extend(batch)
        if page == 1 or len(batch) == 10000:
            print(f"    page {page}: +{len(batch)} txs (total {len(all_txs)})")
        if len(batch) < 10000:
            break
        page += 1
        time.sleep(0.25)
    return all_txs


def main():
    if not os.path.exists(PROTOCOLS_CSV):
        print(f"ERROR: {PROTOCOLS_CSV} not found.")
        sys.exit(1)

    df = pd.read_csv(PROTOCOLS_CSV)
    print(f"Loaded {len(df)} protocols from {PROTOCOLS_CSV}")

    print(f"\nQ1 2026 window (computed at runtime):")
    print(f"  START: {Q1_START}  -> {datetime.fromtimestamp(Q1_START, tz=timezone.utc)}")
    print(f"  END:   {Q1_END}    -> {datetime.fromtimestamp(Q1_END, tz=timezone.utc)}")
    print("  ^ VERIFY these two dates say January 1 2026 and March 31 2026 before continuing.\n")

    print("Resolving Q1 2026 block boundaries...")
    try:
        b_start = block_at(Q1_START, "after")
        time.sleep(0.3)
        b_end = block_at(Q1_END, "before")
        time.sleep(0.3)
        print(f"  blocks: {b_start:,} -> {b_end:,}")
        print(f"  (sanity check: Ethereum passed block 25,000,000 on May 1 2026 — "
              f"Q1 2026 should resolve to roughly 24.1M-24.8M. If these numbers "
              f"are far below that, something is still wrong — stop and check.)\n")
    except Exception as e:
        print(f"  Block lookup failed ({e}) — cannot proceed without a verified range.")
        sys.exit(1)

    summary = []
    for _, row in df.iterrows():
        pid = str(row["protocol"]).strip()
        addr = str(row["address"]).strip() if pd.notna(row["address"]) else ""

        if not addr or is_placeholder(addr):
            print(f"{pid:<8} — skipped (no valid address on file)")
            summary.append((pid, "SKIPPED", 0))
            continue

        print(f"{pid:<8} — downloading ({addr})")
        txs = fetch_range(addr, b_start, b_end)
        print(f"{'':<8}   Q1 2026 total: {len(txs)} transactions")

        result = {
            "status":  "1" if txs else "0",
            "message": "OK" if txs else "No transactions found",
            "result":  txs,
        }
        out_path = os.path.join(OUTDIR, f"{pid}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

        summary.append((pid, "OK", len(txs)))
        time.sleep(0.3)

    print("\n" + "=" * 60)
    print("SUMMARY")
    for pid, status, n in summary:
        flag = "  <-- capped, may be incomplete" if n == 10000 else ""
        print(f"  {pid:<8} {status:<8} {n:>6} txs{flag}")

    print("\nDone. Now run:")
    print("  cd ..")
    print("  python run_pipeline.py --from 6")


if __name__ == "__main__":
    main()
