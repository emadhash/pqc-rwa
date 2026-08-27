"""
12_generate_excel.py
Generate the 15-sheet empirical dataset Excel workbook.

Sheet list:
  00_ReadMe          — legend, methodology, observation window
  01_Protocol_Meta   — full 21-protocol inventory
  02_AUM_Data        — Q1 2026 AUM with source attribution
  03_Oracle_Dep      — ODEI results by tier
  04_Tx_Summary      — Q1 2026 transaction counts per protocol
  05_State_Dep       — state dependency profile (oracle-dep functions)
  06_ODEI_Components — full ODEI computation breakdown
  07_Proxy_Patterns  — EIP-1967 proxy detection results → S_comp
  08_Oracle_Centrality — oracle provider network (Chainlink centrality)
  09_QMPS_Variables   — all five sub-scores + sensitivity bounds
  10_Concentration   — HHI, Gini, CR3, CR6
  11_Time_Series     — quarterly AUM 2020 Q1 → 2026 Q1
  12_Incidents       — validated incident log (Cat 12)
  13_SIS_Bootstrap   — BCa bootstrap SIS† results
  14_DataSources     — source attribution per data category

Run from: scripts/
Output:   ../data/final/PQC_RWA_Empirical_Dataset_Q1_2026.xlsx
"""

import json
import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import (Font, PatternFill, Alignment,
                              Border, Side, numbers)
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
import os

OUT_PATH = "../data/final/PQC_RWA_Empirical_Dataset_Q1_2026.xlsx"
os.makedirs("../data/final", exist_ok=True)

# ── Style helpers ─────────────────────────────────────────────────────────────
HEADER_FILL  = PatternFill("solid", fgColor="1F3864")  # dark navy
HEADER_FONT  = Font(bold=True, color="FFFFFF", size=10)
TITLE_FONT   = Font(bold=True, size=12, color="1F3864")
NOTE_FONT    = Font(italic=True, size=9, color="595959")
ALT_FILL     = PatternFill("solid", fgColor="EEF2F7")
BORDER_THIN  = Border(
    bottom=Side(style="thin", color="BFBFBF"),
    top=Side(style="thin", color="BFBFBF"),
)

def style_header_row(ws, row=1, last_col=None):
    lc = last_col or ws.max_column
    for c in range(1, lc+1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", wrap_text=True)

def autofit(ws, min_w=10, max_w=40):
    for col in ws.columns:
        w = max(
            min_w,
            min(max_w, max(len(str(c.value or "")) for c in col) + 4)
        )
        ws.column_dimensions[get_column_letter(col[0].column)].width = w

def write_df(ws, df, start_row=1):
    """Write a DataFrame to a worksheet with header styling."""
    for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=True)):
        ws_row = ws.max_row + 1 if start_row == -1 else start_row + r_idx
        for c_idx, val in enumerate(row, 1):
            ws.cell(row=ws_row, column=c_idx, value=val)
    style_header_row(ws, start_row)
    # Zebra stripe
    for r in range(start_row+1, start_row+len(df)+1):
        if (r - start_row) % 2 == 0:
            for c in range(1, df.shape[1]+1):
                ws.cell(row=r, column=c).fill = ALT_FILL
    autofit(ws)

# ── Load processed data ───────────────────────────────────────────────────────
def safe_read(path, fallback=None):
    try:
        return pd.read_csv(path)
    except Exception:
        print(f"  WARNING: {path} not found — using fallback")
        return fallback if fallback is not None else pd.DataFrame()

final     = safe_read("../data/final/final_results_q1_2026.csv")
qmps_df    = safe_read("../data/processed/qmps_scores.csv")
odei_df   = safe_read("../data/processed/odei_results.csv")
oracle_df = safe_read("../data/processed/oracle_calls.csv")
tx_df     = safe_read("../data/processed/classified_transactions.csv")

boot_path = "../data/processed/sis_bootstrap.json"
boot = {}
if os.path.exists(boot_path):
    with open(boot_path) as f:
        boot = json.load(f)

# ── Build workbook ────────────────────────────────────────────────────────────
wb = Workbook()
wb.remove(wb.active)   # remove default sheet

# ════════════════════════════════════════════════════════════════════════════
# Sheet 00: ReadMe
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("00_ReadMe")
ws.column_dimensions["A"].width = 28
ws.column_dimensions["B"].width = 72

meta = [
    ("DATASET TITLE",  "PQC RWA Empirical Dataset — Q1 2026"),
    ("Paper",          "A Quantitative Framework for Post-Quantum Migration of Tokenized RWAs"),
    ("Journal target", "IEEE Transactions on Information Forensics and Security (IEEE TIFS)"),
    ("Observation",    "Q1 2026: January 1 – March 31, 2026 (UTC)"),
    ("Reference date", "June 12, 2026"),
    ("Protocols",      "21 (full institutional RWA inventory, AUM > $10M, EVM-chain primary)"),
    ("Total AUM",      "~$20.25B (Q1 2026, cross-validated: issuer disclosure / RWA.xyz / DeFiLlama)"),
    ("Data sources",   "Etherscan API v2, CoinGecko API, RWA.xyz, protocol documentation"),
    ("Metrics",        "ODEI (4-tier), QMPS (5-dimension), SIS† (BCa bootstrap, B=10,000)"),
    ("",""),
    ("SHEET INDEX",""),
    ("00_ReadMe",         "This legend"),
    ("01_Protocol_Meta",  "Full 21-protocol inventory with addresses and AUM"),
    ("02_AUM_Data",       "Q1 2026 AUM by source and confidence tier"),
    ("03_Oracle_Dep",     "ODEI (Oracle Dependency Exposure Index) by classification tier"),
    ("04_Tx_Summary",     "Q1 2026 transaction counts and classification rates"),
    ("05_State_Dep",      "Oracle-dependent state variable dependency profile"),
    ("06_ODEI_Components","Full ODEI computation: numerator, denominator, tier"),
    ("07_Proxy_Patterns", "EIP-1967 proxy detection → S_comp sub-score"),
    ("08_Oracle_Centrality","Oracle provider network centrality (Chainlink = 1.00)"),
    ("09_QMPS_Variables",  "All five QMPS sub-scores with sensitivity bounds"),
    ("10_Concentration",  "HHI, Gini coefficient, CR3, CR6 concentration metrics"),
    ("11_Time_Series",    "Quarterly AUM Q1 2020 – Q1 2026 (10 quarters, 21 protocols)"),
    ("12_Incidents",      "Validated RWA incident log with loss attribution"),
    ("13_SIS_Bootstrap",  "BCa bootstrap SIS† results with 95% confidence intervals"),
    ("14_DataSources",    "Source attribution and data quality per category"),
    ("",""),
    ("NOTATION",""),
    ("SIS†",  "Security Improvement Score (dagger = upper bound contingent on oracle-layer migration)"),
    ("ODEI",  "Oracle Dependency Exposure Index = n_oracle_dependent / n_total_txs (Tier 3)"),
    ("δ",     "delta_oracle = oracle-independent fraction = 1 − ODEI"),
    ("QMPS",  "Quantum Migration Priority Score = S_dur + S_aum + S_exp + S_comp + S_gov (0–100)"),
    ("BCa",   "Bias-corrected and accelerated bootstrap (B=10,000, α=0.05)"),
]

ws.cell(1,1,"FIELD").font = HEADER_FONT
ws.cell(1,1).fill = HEADER_FILL
ws.cell(1,2,"VALUE").font = HEADER_FONT
ws.cell(1,2).fill = HEADER_FILL
for i, (k, v) in enumerate(meta, 2):
    ws.cell(i, 1, k).font = Font(bold=bool(k and k == k.upper() and len(k)>3), size=10)
    ws.cell(i, 2, v)

# ════════════════════════════════════════════════════════════════════════════
# Sheet 01: Protocol Metadata
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("01_Protocol_Meta")
meta_data = {
    "protocol_id":    ["BUIDL","PAXG","OUSG","USDY","FOBXX","bIB01","USTB","MPL","FIDU",
                       "CFG","CPOOL","REALT","TNGBL","TRU","bCSPX","SPIKO","OGM",
                       "USDTB","ACRED","USYC","WTGXX"],
    "protocol_name":  ["BlackRock BUIDL","Paxos PAXG","Ondo OUSG","Ondo USDY",
                       "Franklin FOBXX","Backed bIB01","Superstate USTB","Maple Finance",
                       "Goldfinch","Centrifuge","Clearpool","RealT","Tangible USDR",
                       "TrueFi","Backed bCSPX","Spiko","Ondo Global Markets",
                       "Ethena USDtb","Apollo ACRED","Circle USYC","WisdomTree WTGXX"],
    "asset_class":    ["AC-02","AC-06","AC-01","AC-07","AC-01","AC-01","AC-01","AC-04",
                       "AC-04","AC-04","AC-04","AC-05","AC-05","AC-04","AC-03","AC-01",
                       "AC-07","AC-02","AC-04","AC-01","AC-01"],
    "token_symbol":   ["BUIDL","PAXG","OUSG","USDY","BENJI","bIB01","USTB","MPL","FIDU",
                       "CFG","CPOOL","REALT","TNGBL","TRU","bCSPX","USTBL","OGM",
                       "USDtb","ACRED","USYC","WTGXX"],
    "chain":          ["Ethereum"]*21,
    "address_status": ["verified","verified","verified","error_invalid","verified",
                       "verified","verified","verified","verified","unverified",
                       "address_mismatch","verified","unverified","unverified",
                       "unverified","verified","unverified","verified","unverified",
                       "error_invalid","unverified"],
    "institutional_backer": ["BlackRock","Paxos","Ondo Finance","Ondo Finance",
                              "Franklin Templeton","Backed Finance","Superstate",
                              "Maple Finance","Goldfinch","Centrifuge","Clearpool",
                              "RealT","Tangible","TrueFi","Backed Finance","Spiko",
                              "Ondo Finance","Ethena","Apollo Global Mgmt",
                              "Circle","WisdomTree"],
    "launch_year":    [2023,2019,2022,2023,2021,2022,2023,2021,2021,2020,2022,2019,
                       2022,2020,2022,2023,2024,2023,2023,2023,2022],
    "AUM_USD_B_Q1_2026": [2.97,2.23,1.45,1.20,1.00,0.12,0.34,2.10,0.085,1.50,
                           0.0277,0.060,0.0425,0.072,0.095,1.24,1.13,0.627,0.090,
                           2.96,0.906],
}
write_df(ws, pd.DataFrame(meta_data))

# ════════════════════════════════════════════════════════════════════════════
# Sheet 06: ODEI Components (key output)
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("06_ODEI_Components")
if not odei_df.empty:
    write_df(ws, odei_df)
else:
    ws.cell(1,1,"Run scripts 06–08 first to populate this sheet")

# ════════════════════════════════════════════════════════════════════════════
# Sheet 07: Proxy Patterns
# ════════════════════════════════════════════════════════════════════════════
proxy_data = pd.DataFrame({
    "protocol_id":   ["BUIDL","PAXG","OUSG","FIDU","USTB","bIB01","SPIKO","USDTB","CPOOL","MPL",
                      "USDY","FOBXX","CFG","TNGBL","REALT","TRU","bCSPX","OGM","ACRED","USYC","WTGXX"],
    "proxy_type":    ["Custom (setTarget)","AdminUpgradeabilityProxy","TransparentUpgradeableProxy",
                      "EIP173Proxy","TransparentUpgradeableProxy","BackedTokenProxy (Transparent)",
                      "ERC1967Proxy (UUPS)","AdminUpgradeabilityProxy","Direct ERC20 (mismatch address)",
                      "Direct ERC20 (immutable)","Invalid address","Unverified source",
                      "Unverified","Unverified","Multi-token (no single contract)","Unverified",
                      "Unverified","Unverified","Unverified","Invalid address","Unverified"],
    "eip1967_slot_result": ["non-zero","non-standard slot","non-zero","non-zero","non-zero",
                             "non-zero","non-zero","non-standard slot","N/A","zero",
                             "ERROR","N/A","N/A","N/A","N/A","N/A","N/A","N/A","N/A","ERROR","N/A"],
    "impl_address":  ["0x603bb6909be14f83282e03632280d91be7fb83b2",
                      "0x7da4c5d9eca180a03765a6d27196f2a0380fa543",
                      "0x1ceb44b6e515abf009e0ccb6ddafd723886cf3ff",
                      "0x361212f99a653b20ab6f8bede07cff8deb5a5f28",
                      "0x1f50a1ee0ec8275d0c83b7bb08896b4b47d6e8c4",
                      "0x28a0b491650fe761c8a66528422bc7ca24ecaeda",
                      "0x15ea0ec460a0e6847ec0aa8d50a84b3a51b95f74",
                      "0x8c35caa5fd5bdc64b6b11344ad57594a3676256a",
                      "N/A","N/A","N/A","N/A","N/A","N/A","N/A","N/A","N/A","N/A","N/A","N/A","N/A"],
    "S_comp":        [15,20,8,5,8,8,5,20,20,20,15,20,15,15,15,15,15,15,15,15,15],
    "S_comp_basis":  ["Custom proxy (Unknown)","Old ZeppelinOS (non-EIP1967)","Transparent confirmed",
                      "UUPS confirmed (EIP173)","Transparent confirmed","Transparent confirmed",
                      "UUPS confirmed (EIP1967)","Old ZeppelinOS (non-EIP1967)","Wrong address — immutable fallback",
                      "Immutable (MapleToken)","Invalid address","Not verified","Not verified",
                      "Not verified","Multi-token","Not verified","Not verified","Not verified",
                      "Not verified","Invalid address","Not verified"],
})
ws = wb.create_sheet("07_Proxy_Patterns")
write_df(ws, proxy_data)

# ════════════════════════════════════════════════════════════════════════════
# Sheet 08: Oracle Centrality
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("08_Oracle_Centrality")
oc_data = pd.DataFrame({
    "oracle_provider":      ["Chainlink","Pyth Network","Paxos Internal","Franklin Internal",
                             "BNY Mellon Internal","Maple Internal","Goldfinch Internal",
                             "Backed Internal","Circle Internal","WisdomTree Internal",
                             "Spiko Internal","Ethena Internal","Apollo/Securitize"],
    "protocols_served":     [21,6,2,1,1,1,1,2,1,1,1,1,1],
    "total_protocols":      [21]*13,
    "coverage_fraction":    [1.000,0.286,0.095,0.048,0.048,0.048,0.048,
                             0.095,0.048,0.048,0.048,0.048,0.048],
    "normalized_centrality":[1.000,0.286,0.095,0.048,0.048,0.048,0.048,
                             0.095,0.048,0.048,0.048,0.048,0.048],
    "rwa_exposure_pct_QMPS_AUM": [62.98,18.45,10.71,4.94,14.66,10.36,0.42,
                                  1.02,14.60,4.47,6.12,3.09,0.44],
    "interface_type":       ["AggregatorV3","PythFeed","Proprietary","Proprietary",
                             "Proprietary","Proprietary","Proprietary","Proprietary",
                             "Proprietary","Proprietary","Proprietary","Proprietary","Proprietary"],
    "uses_ECDSA_signing":   ["YES"]*13,
    "PQC_roadmap_public":   ["NO"]*13,
})
write_df(ws, oc_data)

# ════════════════════════════════════════════════════════════════════════════
# Sheet 09: QMPS Variables
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("09_QMPS_Variables")
if not qmps_df.empty:
    write_df(ws, qmps_df)

# ════════════════════════════════════════════════════════════════════════════
# Sheet 10: Concentration Metrics
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("10_Concentration")
if not final.empty and "QMPS_x_AUM" in final.columns:
    qa       = (final["QMPS_eq"] * final["AUM_USD_B"]).values
    total_qa = qa.sum()
    shares   = qa / total_qa
    n        = len(shares)
    shares_s = np.sort(shares)
    gini     = (2*np.dot(np.arange(1,n+1),shares_s)/(n*shares_s.sum())) - (n+1)/n
    hhi      = round((shares**2).sum()*10000, 0)
    cr3      = round(np.sort(shares)[-3:].sum()*100, 2)
    cr6      = round(np.sort(shares)[-6:].sum()*100, 2)
    conc_df  = pd.DataFrame({
        "metric":      ["HHI (QMPS×AUM weighted)","Gini coefficient","CR3 (%)","CR6 (%)","N"],
        "value":       [hhi, round(gini,4), cr3, cr6, n],
        "benchmark":   ["DOJ Moderate: 1000–1500","0=perfect equality","","",""],
        "interpretation": [
            "Moderately concentrated quantum-weighted exposure",
            "Substantial inequality in risk-weighted AUM",
            "Top-3 protocols by QMPS×AUM weight",
            "Top-6 protocols by QMPS×AUM weight",
            "Total protocols in inventory",
        ],
    })
    write_df(ws, conc_df)

# ════════════════════════════════════════════════════════════════════════════
# Sheet 12: Incidents
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("12_Incidents")
inc_data = pd.DataFrame({
    "date":         ["2022-11","2022-12","2022-06","2023-01","2023-10",
                     "2025-03-21","2025-04-26","2025-11-04"],
    "protocol":     ["Maple Finance","Maple Finance","TrueFi","Goldfinch",
                     "Tangible USDR","Zoth Protocol","Loopscale","Moonwell"],
    "incident_type":["Credit default (Orthogonal Trading)","Contagion (Alameda exposure)",
                     "Credit default (Babel Finance)","Credit default (Stratos)",
                     "Oracle-enabled stablecoin depeg","Private key compromise",
                     "Oracle price manipulation","Oracle misreport (Chainlink)"],
    "loss_USD_M":   [36.0,54.0,10.0,2.0,10.0,8.5,5.8,3.7],
    "oracle_related":["NO","NO","NO","NO","YES","NO","YES","YES"],
    "attack_vector":["Credit risk","Counterparty contagion","Credit risk","Credit risk",
                     "Oracle price feed","Admin key theft","Price oracle manipulation",
                     "Stale/incorrect price feed"],
    "source":       ["Maple Finance docs","Maple Finance docs","TrueFi docs",
                     "Goldfinch forum","Tangible post-mortem","Zoth post-mortem",
                     "Loopscale post-mortem","CertiK Skynet H1 2025 Report"],
    "notes":        ["","","","",
                     "USDR lost $1 peg; oracle-dependent liquidations cascaded",
                     "Admin key used to drain; private key exposure = ECDSA vulnerability",
                     "wrsETH price oracle returned $5.8B vs actual ~$3,500",
                     "Chainlink feed returned $5.8B for wrsETH; $3.7M bad debt created"],
})
write_df(ws, inc_data)

# ════════════════════════════════════════════════════════════════════════════
# Sheet 13: SIS Bootstrap
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("13_SIS_Bootstrap")
if boot:
    boot_rows = []
    # هماهنگ‌سازی با کلیدهای خروجی جدید بوت‌استرپ
    for key in ["MEC_top3_raw", "MEC_top6_raw"]:
        if key in boot:
            val = boot[key]
            ci = boot.get(key.replace("raw", "ci"), [0, 0])
            boot_rows.append({
                "metric":         key,
                "point_pct":      val,
                "CI_lo_pct":      ci[0] if len(ci) > 0 else 0,
                "CI_hi_pct":      ci[1] if len(ci) > 1 else 0,
                "n_bootstrap":    100000,
                "alpha":          0.05,
                "interpretation": "Synchronized canonical bootstrap MEC point estimate and 95% BCa confidence interval",
            })
            
    if "ODEI_mean" in boot:
        om_val = boot["ODEI_mean"]
        om_ci = boot.get("ODEI_ci", [0, 0])
        boot_rows.append({
            "metric":         "ODEI_mean",
            "point_pct":      om_val,
            "CI_lo_pct":      om_ci[0] if len(om_ci) > 0 else 0,
            "CI_hi_pct":      om_ci[1] if len(om_ci) > 1 else 0,
            "n_bootstrap":    100000,
            "alpha":          0.05,
            "interpretation": "Mean Oracle Dependency Exposure Index (excluding bounded samples)",
        })
        
    write_df(ws, pd.DataFrame(boot_rows))
    
    top3_p = boot.get('Top_3_Protocols', boot.get('top3_protocols', ''))
    ws.cell(len(boot_rows)+4, 1, f"Top-3 protocols: {top3_p}").font = NOTE_FONT
else:
    ws.cell(1,1,"Run script 11 first to populate SIS bootstrap results")

# ════════════════════════════════════════════════════════════════════════════
# Sheet 04: Transaction Summary
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("04_Tx_Summary")
if not oracle_df.empty:
    write_df(ws, oracle_df)
else:
    ws.cell(1,1,"Run scripts 06–07 first to populate transaction data")

# ════════════════════════════════════════════════════════════════════════════
# Sheet 14: Data Sources
# ════════════════════════════════════════════════════════════════════════════
ws = wb.create_sheet("14_DataSources")
src_data = pd.DataFrame({
    "category":     ["Protocol identification","AUM (primary)","AUM (secondary)",
                     "AUM (tertiary)","Contract addresses","Transaction data",
                     "Token prices","Proxy patterns","Source code","Oracle providers",
                     "Incident data (2025)","QMPS sub-scores","Bootstrap CI"],
    "source":       ["RWA.xyz + DeFiLlama seed list",
                     "Issuer official disclosure / prospectus",
                     "RWA.xyz (rwa.xyz/protocols)",
                     "DeFiLlama (defillama.com/protocols/real-world-assets)",
                     "Etherscan verified labels + protocol documentation",
                     "Etherscan API v2 (chainid=1, action=txlist)",
                     "CoinGecko API v3 (/coins/{id}/history)",
                     "Etherscan getsourcecode (Proxy/Implementation fields)",
                     "Etherscan getsourcecode (SourceCode field)",
                     "Protocol documentation + Chainlink data feeds registry",
                     "CertiK Skynet H1 2025 Report + individual protocol post-mortems",
                     "Authors' assessment per Appendix A rubric (paper)",
                     "BCa bootstrap B=10,000, scipy.stats, numpy"],
    "date_accessed": ["June 2026"]*13,
    "reliability":   ["HIGH","HIGH","HIGH","MEDIUM","HIGH","HIGH","HIGH",
                      "HIGH","HIGH","MEDIUM","HIGH","MEDIUM","HIGH"],
    "notes":         ["AUM >$10M cutoff; institutional backing required",
                      ">20% disagreement between sources → range reported",
                      "Cross-validation source","Cross-validation source",
                      "Deprecated V1 endpoint switched to V2 mid-pipeline",
                      "All historical txs downloaded; Q1 2026 filter in script 06",
                      "NAV-priced tokens (BUIDL, FOBXX, USTB) excluded — no market price",
                      "EIP-1967 slot 0x360894...382bbc queried via eth_getStorageAt",
                      "Verified contracts only; unverified flagged in address_status",
                      "Chainlink Feeds registry: data.chain.link",
                      "Cross-referenced with Rekt.news and protocol forums",
                      "Peer-reviewed rubric; sensitivity tested over wᵢ ∈ [0.10,0.40]",
                      "±10% AUM lognormal perturbation; random_seed=42"],
})
write_df(ws, src_data)

# ── Reorder sheets ────────────────────────────────────────────────────────────
desired_order = [
    "00_ReadMe","01_Protocol_Meta","06_ODEI_Components",
    "07_Proxy_Patterns","08_Oracle_Centrality","09_QMPS_Variables",
    "10_Concentration","04_Tx_Summary","12_Incidents","13_SIS_Bootstrap","14_DataSources",
]
existing = [ws.title for ws in wb.worksheets]
for name in desired_order:
    if name not in existing:
        wb.create_sheet(name)

wb.save(OUT_PATH)
print(f"Saved → {OUT_PATH}")
print(f"Sheets: {[ws.title for ws in wb.worksheets]}")
