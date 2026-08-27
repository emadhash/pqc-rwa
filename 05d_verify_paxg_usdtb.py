"""
05d_verify_paxg_usdtb.py
Targeted verification for PAXG and USDTB, which both returned exactly
1,000 transactions in the full-quarter pull from 05c — a suspiciously
round number with no error/warning, worth confirming independently.

Splits Q1 2026 into three monthly sub-ranges (Jan/Feb/Mar) and pulls
each separately. If the monthly sums exceed 1,000, the full-quarter
pull was silently truncated and the monthly data (concatenated) is
the correct, complete dataset to use instead.

Run from: scripts/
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

MONTHS = [
    ("Jan", datetime(2026, 1, 1,  0,  0,  0, tzinfo=timezone.utc),
             datetime(2026, 1, 31, 23, 59, 59, tzinfo=timezone.utc)),
    ("Feb", datetime(2026, 2, 1,  0,  0,  0, tzinfo=timezone.utc),
             datetime(2026, 2, 28, 23, 59, 59, tzinfo=timezone.utc)),
    ("Mar", datetime(2026, 3, 1,  0,  0,  0, tzinfo=timezone.utc),
             datetime(2026, 3, 31, 23, 59, 59, tzinfo=timezone.utc)),
]

TARGETS = {
    "PAXG":  "0x45804880de22913dafe09f4980848ece6ecbaf78",
    "USDTB": "0x6c3ea9036406852006290770BEdFcAbA0e23A0e8",
}
OUTDIR = "../data/raw/transactions"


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
            print(f"      Warning: {d.get('message')} — {str(d.get('result',''))[:70]}")
            break
        batch = d["result"]
        all_txs.extend(batch)
        if len(batch) < 10000:
            break
        page += 1
        time.sleep(0.25)
    return all_txs


def main():
    for pid, addr in TARGETS.items():
        print(f"\n{'='*60}\n{pid} ({addr})\n{'='*60}")
        combined = []
        for label, start_dt, end_dt in MONTHS:
            b_start = block_at(int(start_dt.timestamp()), "after")
            time.sleep(0.25)
            b_end = block_at(int(end_dt.timestamp()), "before")
            time.sleep(0.25)
            txs = fetch_range(addr, b_start, b_end)
            print(f"  {label} 2026 (blocks {b_start:,}-{b_end:,}): {len(txs)} txs")
            combined.extend(txs)
            time.sleep(0.3)

        print(f"  {'-'*40}")
        print(f"  Monthly sum: {len(combined)} txs")
        print(f"  Full-quarter pull (from 05c) reported: 1000 txs")
        if len(combined) > 1000:
            print(f"  >>> CONFIRMED TRUNCATION: full-quarter pull was missing "
                  f"{len(combined)-1000} transactions.")
            # Deduplicate by hash just in case of boundary overlap, then overwrite
            seen = set()
            deduped = []
            for tx in combined:
                h = tx.get("hash")
                if h not in seen:
                    seen.add(h)
                    deduped.append(tx)
            result = {"status": "1", "message": "OK", "result": deduped}
            out_path = os.path.join(OUTDIR, f"{pid}.json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2)
            print(f"  Overwrote {out_path} with {len(deduped)} complete, deduplicated txs.")
        else:
            print(f"  Monthly sum matches or is below 1000 — the full-quarter "
                  f"pull for {pid} appears to have been complete after all.")

    print("\nDone. If any protocol was corrected above, re-run:")
    print("  cd ..")
    print("  python run_pipeline.py --from 6")


if __name__ == "__main__":
    main()
