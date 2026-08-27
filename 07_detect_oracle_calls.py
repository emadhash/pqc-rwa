"""
07_detect_oracle_calls.py  —  Build per-protocol oracle call profile

Reads classified_transactions.csv (from 06) and aggregates per protocol:
  n_oracle_dependent, n_oracle_independent, n_unclassified,
  classification_rate, and the most-called oracle-dependent selectors.

Column schema expected from 06_classify_transactions.py:
  protocol, hash, timestamp, blockNumber, selector, label, value_eth, gasUsed
  (label ∈ {"oracle_dependent","oracle_independent","unclassified"})

Run from: scripts/
Input:    ../data/processed/classified_transactions.csv
Output:   ../data/processed/oracle_calls.csv
"""

import pandas as pd
import os
import sys

IN_PATH  = "../data/processed/classified_transactions.csv"
OUT_PATH = "../data/processed/oracle_calls.csv"
REQUIRED_COLS = {"protocol", "selector", "label"}


def main():
    os.makedirs("../data/processed", exist_ok=True)

    if not os.path.exists(IN_PATH):
        print(f"ERROR: {IN_PATH} not found. Run 06_classify_transactions.py first.")
        # Write empty file so downstream scripts can still run with full Tier 1 fallback
        pd.DataFrame(columns=[
            "protocol", "n_q1_2026_total", "n_oracle_dependent",
            "n_oracle_independent", "n_unclassified", "classification_rate",
            "oracle_dep_frac", "oracle_indep_frac",
            "top_oracle_dep_selectors", "unique_dep_selectors", "unique_indep_selectors",
        ]).to_csv(OUT_PATH, index=False)
        return

    df = pd.read_csv(IN_PATH)

    if df.empty:
        print(f"WARNING: {IN_PATH} has 0 rows (no Q1 2026 transactions were classified).")
        pd.DataFrame(columns=[
            "protocol", "n_q1_2026_total", "n_oracle_dependent",
            "n_oracle_independent", "n_unclassified", "classification_rate",
            "oracle_dep_frac", "oracle_indep_frac",
            "top_oracle_dep_selectors", "unique_dep_selectors", "unique_indep_selectors",
        ]).to_csv(OUT_PATH, index=False)
        return

    missing = REQUIRED_COLS - set(df.columns)
    if missing:
        print(f"ERROR: {IN_PATH} is missing required columns: {sorted(missing)}")
        print(f"       Found columns: {list(df.columns)}")
        print(f"       This means 06_classify_transactions.py wrote a different schema")
        print(f"       than 07 expects. Re-copy the latest 06 and 07 together and re-run.")
        sys.exit(1)

    rows = []
    for protocol, g in df.groupby("protocol"):
        dep   = g[g["label"] == "oracle_dependent"]
        indep = g[g["label"] == "oracle_independent"]
        unc   = g[g["label"] == "unclassified"]

        n_total = len(g)
        n_dep   = len(dep)
        n_indep = len(indep)
        n_unc   = len(unc)

        top_dep_selectors = (
            dep["selector"].value_counts().head(5).to_dict()
            if n_dep > 0 else {}
        )

        rows.append({
            "protocol":                 protocol,
            "n_q1_2026_total":          n_total,
            "n_oracle_dependent":       n_dep,
            "n_oracle_independent":     n_indep,
            "n_unclassified":           n_unc,
            "oracle_dep_frac":          round(n_dep   / n_total, 4) if n_total > 0 else None,
            "oracle_indep_frac":        round(n_indep / n_total, 4) if n_total > 0 else None,
            "classification_rate":      round((n_dep + n_indep) / n_total, 4) if n_total > 0 else None,
            "top_oracle_dep_selectors": str(top_dep_selectors),
            "unique_dep_selectors":     dep["selector"].nunique(),
            "unique_indep_selectors":   indep["selector"].nunique(),
        })

    out = pd.DataFrame(rows).sort_values("oracle_dep_frac", ascending=False)
    out.to_csv(OUT_PATH, index=False)

    print("Oracle call profiles:")
    print(out[["protocol", "n_q1_2026_total", "n_oracle_dependent",
               "n_oracle_independent", "n_unclassified",
               "oracle_dep_frac", "classification_rate"]].to_string(index=False))
    print(f"\nSaved {len(out)} protocol profiles → {OUT_PATH}")


if __name__ == "__main__":
    main()
