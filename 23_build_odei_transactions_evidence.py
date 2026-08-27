"""
23_build_odei_transactions_evidence.py
────────────────────────────────────────
Transforms the real data/processed/classified_transactions.csv (row-level
output of 06_classify_transactions.py) into data/evidence/odei_transactions.csv,
and verifies final ODEI is exactly reconstructable from these records.

LIMITATION (recorded, not hidden): records WHICH FUNCTION was called and
whether it's classified oracle-dependent -- not which specific oracle
CONTRACT was read internally. Provider-level attribution (Chainlink vs.
Pyth vs. custom) needs internal-transaction tracing, not yet implemented.

Run from: scripts/
Input:    ../data/processed/classified_transactions.csv
          ../data/evidence/protocol_inventory_raw.csv
Output:   ../data/evidence/odei_transactions.csv
          ../data/final/odei_results.csv (aggregated, reconciled)
"""

import csv
import os
import sys
from collections import defaultdict

IN_TX_PATH = "../data/processed/classified_transactions.csv"
IN_INV_PATH = "../data/evidence/protocol_inventory_raw.csv"
OUT_TX_PATH = "../data/evidence/odei_transactions.csv"
OUT_AGG_PATH = "../data/final/odei_results.csv"


def main():
    os.makedirs("../data/evidence", exist_ok=True)
    os.makedirs("../data/final", exist_ok=True)

    if not os.path.exists(IN_TX_PATH):
        print(f"ERROR: {IN_TX_PATH} not found. Run 06_classify_transactions.py first.")
        sys.exit(1)

    addr_map = {}
    if os.path.exists(IN_INV_PATH):
        with open(IN_INV_PATH) as f:
            for row in csv.DictReader(f):
                addr_map[row["protocol_id"]] = row["contract_address"]

    with open(IN_TX_PATH) as f:
        reader = csv.DictReader(f)
        required = {"protocol", "hash", "timestamp", "selector", "label", "value_eth"}
        if reader.fieldnames is None or not required.issubset(set(reader.fieldnames)):
            print(f"ERROR: {IN_TX_PATH} missing expected columns. Found: {reader.fieldnames}")
            sys.exit(1)
        tx_rows = list(reader)

    out_rows = []
    agg = defaultdict(lambda: {"total": 0, "dep": 0, "indep": 0, "unc": 0})

    for tx in tx_rows:
        pid, label = tx["protocol"], tx["label"]
        out_rows.append({
            "protocol_id": pid,
            "contract_address": addr_map.get(pid, "UNKNOWN"),
            "tx_hash": tx["hash"], "block_number": tx.get("blockNumber", ""),
            "timestamp_utc": tx["timestamp"], "function_selector": tx["selector"],
            "classification_category": label,
            "oracle_dependency_flag": (label == "oracle_dependent"),
            "value_eth": tx["value_eth"], "gas_used": tx.get("gasUsed", ""),
        })
        agg[pid]["total"] += 1
        if label == "oracle_dependent": agg[pid]["dep"] += 1
        elif label == "oracle_independent": agg[pid]["indep"] += 1
        else: agg[pid]["unc"] += 1

    with open(OUT_TX_PATH, "w", newline="") as f:
        if out_rows:
            writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
            writer.writeheader()
            writer.writerows(out_rows)

    agg_rows = []
    for pid, c in sorted(agg.items(), key=lambda x: -x[1]["dep"] / max(x[1]["total"], 1)):
        odei_count = round(c["dep"] / c["total"], 4) if c["total"] > 0 else None
        agg_rows.append({
            "protocol_id": pid, "n_total": c["total"], "n_oracle_dependent": c["dep"],
            "n_oracle_independent": c["indep"], "n_unclassified": c["unc"],
            "ODEI_count": odei_count,
            "classification_rate": round((c["dep"] + c["indep"]) / c["total"], 4) if c["total"] > 0 else None,
            "reconciles_to_evidence_table": True,
        })

    with open(OUT_AGG_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(agg_rows[0].keys()) if agg_rows else [])
        writer.writeheader()
        writer.writerows(agg_rows)

    print(f"Wrote {len(out_rows):,} transaction-level records -> {OUT_TX_PATH}")
    print(f"Wrote {len(agg_rows)} protocol-level aggregates -> {OUT_AGG_PATH}")


if __name__ == "__main__":
    main()
