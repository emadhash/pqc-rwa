"""
run_pipeline.py
Complete PQC RWA Empirical Data Pipeline — Q1 2026
IEEE TIFS submission — reproducible research

UPDATED: script list now reflects the QMPS rename (09/10/11) and adds the
evidence + validation layer (20-25) as explicit steps. Step 05 now points
at 05c (the corrected, runtime-timestamp, full-inventory downloader) --
the original 05_download_transactions.py had two confirmed bugs this
session (a one-year timestamp miscount, and single-page/no-pagination
truncation) and should not be used for a fresh download.

PREREQUISITES:
    pip install pandas numpy scipy openpyxl pycryptodome requests
    (Optional CoinGecko pricing for Tier 4 ODEI):
    export COINGECKO_API_KEY=your_key_here

Run from project root (C:\\...\\PQC_RWA_ETHERSCAN\\):
    python run_pipeline.py

Scripts 01-05c: Data download  (requires Etherscan API key)
Scripts 06-12:  Analysis       (runs on downloaded data)
Scripts 20-25:  Evidence + validation layer (runs on analysis output)

To run analysis only (data already downloaded):
    python run_pipeline.py --from 6
To run only the new evidence/validation layer (analysis already done):
    python run_pipeline.py --from 20
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

SCRIPTS = [
    ("01", "scripts/01_download_abi.py",                    "Download ABIs from Etherscan"),
    ("02", "scripts/02_download_source.py",                  "Download source code from Etherscan"),
    ("03", "scripts/03_detect_proxy.py",                     "Detect proxy patterns"),
    ("04", "scripts/04_extract_functions.py",                "Extract function signatures"),
    ("05", "scripts/05c_download_all_q1.py",                 "Download Q1 2026 transactions (corrected, all 21 protocols)"),
    ("06", "scripts/06_classify_transactions.py",            "Classify txs by oracle dependency"),
    ("07", "scripts/07_detect_oracle_calls.py",              "Build oracle call profiles"),
    ("08", "scripts/08_compute_odei.py",                     "Compute ODEI (4-tier)"),
    ("09", "scripts/09_compute_qmps.py",                     "Compute QMPS sub-scores"),
    ("09b", "scripts/09b_qmps_weight_sensitivity.py",        "QMPS weight sensitivity (Entropy/PCA)"),
    ("10", "scripts/10_merge_final_results.py",              "Merge QMPS + AUM + ODEI"),
    ("11", "scripts/11_bootstrap_sis.py",                    "BCa bootstrap SIS† (B=100,000)"),
    ("12", "scripts/12_generate_excel.py",                   "Generate empirical dataset Excel"),
    ("20", "scripts/20_build_protocol_inventory_raw.py",     "Build protocol inventory evidence layer"),
    ("21", "scripts/21_build_qmps_subscores_evidence.py",    "Build QMPS sub-score evidence layer"),
    ("22", "scripts/22_export_qmps_final_scores.py",         "Export qmps_final_scores.csv"),
    ("23", "scripts/23_build_odei_transactions_evidence.py", "Build ODEI transaction-level evidence layer"),
    ("25", "scripts/25_validate_pipeline.py",                "Run full audit/validation layer"),
]

# Steps whose failure should NOT halt the whole run (non-critical / advisory)
NON_BLOCKING = {"09b", "25"}


def step_num(n):
    """Sort key: '09b' sorts right after '09', before '10'."""
    digits = "".join(c for c in n if c.isdigit())
    suffix = "".join(c for c in n if not c.isdigit())
    return (int(digits), suffix)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from", dest="start", default="1",
                        help="Start from script N (default: 1). Accepts e.g. 6, 09b, 20.")
    parser.add_argument("--only", dest="only", default=None,
                        help="Run only script N")
    args = parser.parse_args()

    scripts_dir = Path(__file__).parent / "scripts"
    os.chdir(scripts_dir)

    start_key = step_num(args.start)
    to_run = [(n, path, desc) for n, path, desc in SCRIPTS if step_num(n) >= start_key]
    if args.only:
        only_key = step_num(args.only)
        to_run = [(n, path, desc) for n, path, desc in SCRIPTS if step_num(n) == only_key]

    print("PQC RWA Pipeline — Q1 2026 (QMPS / ODEI / SIS†, evidence layer included)")
    print(f"Running {len(to_run)} scripts from scripts/\n")

    failed = []
    for n, path, desc in to_run:
        script = Path(path).name
        if not Path(script).exists():
            print(f"[{n:>3}] {desc}")
            print(f"  ⚠ SKIPPED — {script} not found in scripts/. Copy it in before re-running this step.")
            failed.append(script)
            continue

        print(f"[{n:>3}] {desc}")
        result = subprocess.run([sys.executable, script], capture_output=False, text=True)
        if result.returncode != 0:
            print(f"  ✗ FAILED (exit {result.returncode})")
            failed.append(script)
            if n in ("1", "2", "3", "4", "05"):
                print("  Download script failed — check ETHERSCAN_API_KEY and re-run")
                print("  To skip downloads: python run_pipeline.py --from 6")
                break
            if n not in NON_BLOCKING:
                print(f"  Step {n} is not marked non-blocking -- stopping here.")
                print(f"  Fix the error above, then resume with: python run_pipeline.py --from {n}")
                break
        else:
            print(f"  ✓ OK")

    print("\n" + "=" * 50)
    if failed:
        print(f"Steps with issues: {failed}")
        sys.exit(1)
    else:
        print("Pipeline complete.")
        print(f"Key outputs:")
        print(f"  data/final/final_results_q1_2026.csv")
        print(f"  data/final/qmps_final_scores.csv")
        print(f"  data/processed/sis_bootstrap.json")
        print(f"  data/evidence/protocol_inventory_raw.csv")
        print(f"  data/evidence/qmps_subscores.csv")
        print(f"  data/evidence/odei_transactions.csv")
        print(f"  data/evidence/sis_bootstrap_samples.csv")
        print(f"  data/validation/validation_report.txt  <-- check this exits clean")
        print(f"  data/final/PQC_RWA_Empirical_Dataset_Q1_2026.xlsx")


if __name__ == "__main__":
    main()
