"""
05f_bounded_fetch_paxg_usdtb.py

Replaces 05e, which ran away: rapid, narrow, back-to-back queries against
the same address (no delay between windows, only within a window's own
page loop) almost certainly triggered rate-limiting/throttling, and the
script had no way to tell a genuine full page from a degraded response —
so it kept splitting instead of converging. Result: an implausible
175,716-tx total for PAXG that is not real data.

This version:
  - Puts a delay before EVERY single API call, not just between pages
    within one window.
  - Hard-caps recursion depth at 4 (i.e. splits the quarter at most
    4 times -> finest sub-window is ~1/16th of the quarter, ~5-6 days).
    If a window is STILL full at that depth, it stops and reports the
    partial count honestly rather than recursing further.
  - Hard-caps total API calls at 150. If that budget runs out, it stops
    and reports what it has, clearly labeled as a partial/lower-bound
    count, rather than silently returning something that looks final.
  - Prints a running call count so you can see it's making steady
    progress, not spinning.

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
OFFSET = 1000
MAX_PAGES = 10
MAX_DEPTH = 4
MAX_CALLS = 150
CALL_DELAY = 0.5   # seconds, applied before EVERY call, no exceptions

Q1_START = int(datetime(2026, 1, 1,  0,  0,  0, tzinfo=timezone.utc).timestamp())
Q1_END   = int(datetime(2026, 3, 31, 23, 59, 59, tzinfo=timezone.utc).timestamp())

TARGETS = {
    "PAXG":  "0x45804880de22913dafe09f4980848ece6ecbaf78",
    "USDTB": "0x6c3ea9036406852006290770BEdFcAbA0e23A0e8",
}
OUTDIR = "../data/raw/transactions"

state = {"calls": 0, "budget_exhausted": False}


def throttled_get(params):
    if state["calls"] >= MAX_CALLS:
        state["budget_exhausted"] = True
        return None
    time.sleep(CALL_DELAY)
    state["calls"] += 1
    r = requests.get(BASE, params=params, timeout=30)
    print(f"    [{state['calls']}/{MAX_CALLS} calls]", end="\r")
    return r


def block_at(ts, closest="before"):
    r = throttled_get({
        "chainid": 1, "module": "block", "action": "getblocknobytime",
        "timestamp": ts, "closest": closest, "apikey": API_KEY,
    })
    d = r.json()
    if d.get("status") == "1":
        return int(d["result"])
    raise RuntimeError(f"block lookup failed: {d}")


def fetch_window(address, start_block, end_block):
    all_txs = []
    for page in range(1, MAX_PAGES + 1):
        r = throttled_get({
            "chainid": 1, "module": "account", "action": "txlist",
            "address": address, "startblock": start_block,
            "endblock": end_block, "page": page,
            "offset": OFFSET, "sort": "asc", "apikey": API_KEY,
        })
        if r is None:
            return all_txs, True, "budget_exhausted"
        try:
            d = r.json()
        except Exception:
            return all_txs, True, f"bad_response(http {r.status_code})"
        if d.get("status") != "1":
            msg = str(d.get("result", d.get("message", "")))
            if "No transactions" in msg:
                return all_txs, False, None
            return all_txs, True, msg[:60]
        batch = d["result"]
        all_txs.extend(batch)
        if len(batch) < OFFSET:
            return all_txs, False, None
    return all_txs, True, "hit_page_ceiling"


def fetch_range(address, start_block, end_block, depth=0):
    if state["budget_exhausted"]:
        return [], True

    txs, maybe_more, reason = fetch_window(address, start_block, end_block)

    if not maybe_more:
        return txs, False

    if depth >= MAX_DEPTH or state["budget_exhausted"]:
        print(f"\n{'  '*depth}    STOPPING at [{start_block:,}-{end_block:,}] "
              f"(depth={depth}, reason={reason}) — {len(txs)} txs, "
              f"partial/lower-bound only.")
        return txs, True

    mid = (start_block + end_block) // 2
    print(f"\n{'  '*depth}    [{start_block:,}-{end_block:,}] full ({len(txs)} txs, "
          f"{reason}) -> split at {mid:,} (depth {depth+1})")
    left, l_partial  = fetch_range(address, start_block, mid, depth + 1)
    right, r_partial = fetch_range(address, mid + 1, end_block, depth + 1)
    return left + right, (l_partial or r_partial)


def main():
    print("Resolving Q1 2026 block boundaries...")
    b_start = block_at(Q1_START, "after")
    b_end   = block_at(Q1_END, "before")
    print(f"\n  blocks: {b_start:,} -> {b_end:,}\n")

    for pid, addr in TARGETS.items():
        print(f"{'='*60}\n{pid} ({addr})\n{'='*60}")
        state["calls"] = 0
        state["budget_exhausted"] = False

        txs, is_partial = fetch_range(addr, b_start, b_end)

        seen, deduped = set(), []
        for tx in txs:
            h = tx.get("hash")
            if h not in seen:
                seen.add(h)
                deduped.append(tx)

        status_label = "PARTIAL / LOWER BOUND" if is_partial else "COMPLETE"
        print(f"\n  TOTAL (deduplicated): {len(deduped)} transactions  [{status_label}]")
        print(f"  API calls used: {state['calls']}/{MAX_CALLS}")

        result = {
            "status": "1" if deduped else "0",
            "message": "OK" if deduped else "No transactions found",
            "data_completeness": status_label,
            "result": deduped,
        }
        out_path = os.path.join(OUTDIR, f"{pid}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(f"  Saved -> {out_path}\n")

    print("Done. Now run:")
    print("  cd ..")
    print("  python run_pipeline.py --from 6")


if __name__ == "__main__":
    main()
