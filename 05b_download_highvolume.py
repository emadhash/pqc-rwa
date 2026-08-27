"""
05b_download_highvolume.py
Block-range targeted download for high-volume protocols (PAXG, USDTB)
where a single 10,000-record window doesn't cover the full quarter.

FIXED: Q1_START/Q1_END now computed at runtime instead of hardcoded
epoch literals that were off by exactly one year. See 05c for detail.

SUPERSEDED BY 05c_download_all_q1.py, which does this for all 21
protocols, not just these two. Kept here for reference / standalone use.

Run from: scripts/
Then:     cd .. && python run_pipeline.py --from 6
"""

import os, sys, json, time, requests
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))
API_KEY = os.getenv("ETHERSCAN_API_KEY", "")
if not API_KEY:
    print("ERROR: ETHERSCAN_API_KEY not set in .env")
    sys.exit(1)

BASE = "https://api.etherscan.io/v2/api"

Q1_START = int(datetime(2026, 1, 1,  0,  0,  0, tzinfo=timezone.utc).timestamp())
Q1_END   = int(datetime(2026, 3, 31, 23, 59, 59, tzinfo=timezone.utc).timestamp())

TARGETS = {
    "PAXG":  "0x45804880de22913dafe09f4980848ece6ecbaf78",
    "USDTB": "0x6c3ea9036406852006290770BEdFcAbA0e23A0e8",
}
OUTDIR = "../data/raw/transactions"
os.makedirs(OUTDIR, exist_ok=True)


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
        d = r.json()
        if d.get("status") != "1":
            if "No transactions" in str(d.get("result", "")):
                break
            print(f"    Warning: {d.get('message')} {str(d.get('result',''))[:60]}")
            if page > 1:
                print(f"    NOTE: capped — free-tier API limits page*offset <= 10000.")
            break
        batch = d["result"]
        all_txs.extend(batch)
        print(f"    page {page}: +{len(batch)} txs (total {len(all_txs)})")
        if len(batch) < 10000:
            break
        page += 1
        time.sleep(0.25)
    return all_txs


def main():
    print(f"Q1 2026 window (computed at runtime):")
    print(f"  START: {Q1_START} -> {datetime.fromtimestamp(Q1_START, tz=timezone.utc)}")
    print(f"  END:   {Q1_END}   -> {datetime.fromtimestamp(Q1_END, tz=timezone.utc)}\n")

    print("Resolving Q1 2026 block boundaries...")
    b_start = block_at(Q1_START, "after")
    time.sleep(0.3)
    b_end = block_at(Q1_END, "before")
    time.sleep(0.3)
    print(f"  blocks: {b_start:,} -> {b_end:,}")
    print(f"  (sanity check: block 25,000,000 = May 1 2026 — Q1 2026 should be ~24.1M-24.8M)\n")

    for pid, addr in TARGETS.items():
        print(f"\nDownloading {pid} ({addr})...")
        txs = fetch_range(addr, b_start, b_end)
        print(f"  Q1 2026 total: {len(txs)} transactions")
        result = {
            "status":  "1" if txs else "0",
            "message": "OK" if txs else "No transactions found",
            "result":  txs,
        }
        out = os.path.join(OUTDIR, f"{pid}.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(f"  Saved -> {out}")
        time.sleep(0.5)

    print("\nDone. Now run:")
    print("  cd ..")
    print("  python run_pipeline.py --from 6")


if __name__ == "__main__":
    main()
