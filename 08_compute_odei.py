"""
08_compute_odei.py  —  Compute ODEI per protocol (4-tier hierarchy)

Tier 3 eligibility requires BOTH:
  (a) n_q1_2026_txs >= 10    (minimum transaction volume)
  (b) classification_rate >= 0.50   (>=50% of txs decoded by selector map)

Protocols failing criterion (b) use non-standard function signatures
not in the global selector map and must fall back to Tier 1.
Example: Goldfinch FIDU — classification_rate = 0.004 (0.4%) → Tier 1.

Run from: scripts/
Input:    ../data/processed/oracle_calls.csv
Output:   ../data/processed/odei_results.csv
"""

import pandas as pd
import os

# ── Tier 1 document-based fallback values ────────────────────────────────────
# Used when: (a) no transaction file, (b) <10 Q1 txs, or
#            (c) classification_rate < 0.50 (non-standard selectors)
TIER1 = {
    "BUIDL": {"delta_count": 0.20, "delta_value": 0.25, "confidence": "HIGH"},
    "OUSG":  {"delta_count": 0.25, "delta_value": 0.30, "confidence": "HIGH"},
    "USDY":  {"delta_count": 0.22, "delta_value": 0.25, "confidence": "HIGH"},
    "FOBXX": {"delta_count": 0.45, "delta_value": 0.50, "confidence": "MEDIUM"},
    "bIB01": {"delta_count": 0.28, "delta_value": 0.30, "confidence": "HIGH"},
    "USTB":  {"delta_count": 0.45, "delta_value": 0.50, "confidence": "MEDIUM"},
    "CFG":   {"delta_count": 0.22, "delta_value": 0.25, "confidence": "MEDIUM"},
    "FIDU":  {"delta_count": 0.25, "delta_value": 0.30, "confidence": "HIGH"},
    "CPOOL": {"delta_count": 0.28, "delta_value": 0.30, "confidence": "MEDIUM"},
    "REALT": {"delta_count": 0.82, "delta_value": 0.85, "confidence": "MEDIUM"},
    "TNGBL": {"delta_count": 0.28, "delta_value": 0.30, "confidence": "LOW"},
    "TRU":   {"delta_count": 0.28, "delta_value": 0.30, "confidence": "MEDIUM"},
    "bCSPX": {"delta_count": 0.28, "delta_value": 0.30, "confidence": "LOW"},
    "MPL":   {"delta_count": 0.22, "delta_value": 0.25, "confidence": "HIGH"},
    "PAXG":  {"delta_count": 0.88, "delta_value": 0.85, "confidence": "HIGH"},
    "SPIKO": {"delta_count": 0.30, "delta_value": 0.35, "confidence": "MEDIUM"},
    "OGM":   {"delta_count": 0.25, "delta_value": 0.28, "confidence": "MEDIUM"},
    "USDTB": {"delta_count": 0.10, "delta_value": 0.10, "confidence": "HIGH"},
    "ACRED": {"delta_count": 0.25, "delta_value": 0.28, "confidence": "LOW"},
    "USYC":  {"delta_count": 0.30, "delta_value": 0.35, "confidence": "MEDIUM"},
    "WTGXX": {"delta_count": 0.30, "delta_value": 0.33, "confidence": "MEDIUM"},
}

rows = []
calls_path = "../data/processed/oracle_calls.csv"

if os.path.exists(calls_path):
    calls = pd.read_csv(calls_path)

    seen = set()
    for _, c in calls.iterrows():
        pid     = c["protocol"]
        seen.add(pid)
        n_total = int(c["n_q1_2026_total"])
        n_dep   = int(c["n_oracle_dependent"])
        n_indep = int(c["n_oracle_independent"])
        n_unc   = int(c["n_unclassified"])
        cr      = float(c["classification_rate"]) if pd.notna(c["classification_rate"]) else 0.0

        # ── Tier 3 eligibility ────────────────────────────────────────────
        if n_total >= 10 and cr >= 0.50:
            odei_count  = round(n_dep   / n_total, 4)
            delta_count = round(n_indep / n_total, 4)
            tier        = "Tier 3 — Transaction-Count Analysis"
            confidence  = "HIGH" if cr >= 0.70 else "MEDIUM"
            rows.append({
                "protocol":             pid,
                "n_q1_2026_txs":        n_total,
                "n_oracle_dependent":   n_dep,
                "n_oracle_independent": n_indep,
                "n_unclassified":       n_unc,
                "classification_rate":  round(cr, 4),
                "ODEI_count":           odei_count,
                "ODEI_value":           None,
                "delta_oracle_count":   delta_count,
                "delta_oracle_value":   None,
                "ODEI_tier":            tier,
                "confidence":           confidence,
            })
        else:
            # ── Tier 1 fallback (insufficient txs OR low classification rate)
            reason = "no Q1 tx file" if n_total == 0 else \
                     f"low CR={cr:.3f}" if cr < 0.50 else "insufficient txs"
            fb = TIER1.get(pid)
            if fb:
                rows.append({
                    "protocol":             pid,
                    "n_q1_2026_txs":        n_total,
                    "n_oracle_dependent":   n_dep,
                    "n_oracle_independent": n_indep,
                    "n_unclassified":       n_unc,
                    "classification_rate":  round(cr, 4),
                    "ODEI_count":           round(1 - fb["delta_count"], 4),
                    "ODEI_value":           round(1 - fb["delta_value"], 4),
                    "delta_oracle_count":   fb["delta_count"],
                    "delta_oracle_value":   fb["delta_value"],
                    "ODEI_tier":            f"Tier 1 — Document-Based ({reason})",
                    "confidence":           fb["confidence"],
                })

    # Protocols with no entry in oracle_calls.csv at all
    for pid, fb in TIER1.items():
        if pid not in seen:
            rows.append({
                "protocol":             pid,
                "n_q1_2026_txs":        0,
                "n_oracle_dependent":   0,
                "n_oracle_independent": 0,
                "n_unclassified":       0,
                "classification_rate":  0.0,
                "ODEI_count":           round(1 - fb["delta_count"], 4),
                "ODEI_value":           round(1 - fb["delta_value"], 4),
                "delta_oracle_count":   fb["delta_count"],
                "delta_oracle_value":   fb["delta_value"],
                "ODEI_tier":            "Tier 1 — Document-Based (no Q1 tx file)",
                "confidence":           fb["confidence"],
            })

else:
    print("WARNING: oracle_calls.csv not found — full Tier 1 fallback")
    for pid, fb in TIER1.items():
        rows.append({
            "protocol": pid, "n_q1_2026_txs": 0,
            "n_oracle_dependent": 0, "n_oracle_independent": 0, "n_unclassified": 0,
            "classification_rate": 0.0,
            "ODEI_count":        round(1 - fb["delta_count"], 4),
            "ODEI_value":        round(1 - fb["delta_value"], 4),
            "delta_oracle_count": fb["delta_count"],
            "delta_oracle_value": fb["delta_value"],
            "ODEI_tier":         "Tier 1 — Document-Based",
            "confidence":        fb["confidence"],
        })

df = pd.DataFrame(rows).sort_values("ODEI_count", ascending=False)
os.makedirs("../data/processed", exist_ok=True)
df.to_csv("../data/processed/odei_results.csv", index=False)

print("\n=== ODEI RESULTS ===")
print(df[["protocol","n_q1_2026_txs","ODEI_count","delta_oracle_count",
          "ODEI_tier","confidence"]].to_string(index=False))
print(f"\nSaved → ../data/processed/odei_results.csv")
print(f"\nNOTE: ODEI_value (Tier 4) requires CoinGecko pricing.")
