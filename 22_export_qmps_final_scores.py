"""
22_export_qmps_final_scores.py
─────────────────────────────────
Exports data/final/qmps_final_scores.csv as the canonically-named final
results table requested by the pipeline architecture spec.

This does NOT recompute anything -- the real computation happens in
09_compute_qmps.py (sub-scores) and 10_merge_final_results.py (merge with
ODEI/AUM into ../data/final/final_results_q1_2026.csv, the pipeline's
existing established output name). This script is a thin, documented
alias step so both names are valid and neither can silently drift from
the other: qmps_final_scores.csv is always regenerated FROM
final_results_q1_2026.csv, never maintained as a second independent copy.

Run from: scripts/
Input:    ../data/final/final_results_q1_2026.csv  (from 10_merge_final_results.py)
Output:   ../data/final/qmps_final_scores.csv
"""

import csv
import os
import sys

IN_PATH = "../data/final/final_results_q1_2026.csv"
OUT_PATH = "../data/final/qmps_final_scores.csv"


def main():
    if not os.path.exists(IN_PATH):
        print(f"ERROR: {IN_PATH} not found. Run 10_merge_final_results.py first.")
        sys.exit(1)
    with open(IN_PATH) as f:
        rows = list(csv.DictReader(f))
    with open(OUT_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows -> {OUT_PATH} (verbatim copy of {IN_PATH})")


if __name__ == "__main__":
    main()
