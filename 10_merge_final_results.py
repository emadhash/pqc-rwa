import os
import pandas as pd
import numpy as np

def main():
    qmps_path = "../data/processed/qmps_scores.csv"
    odei_path = "../data/processed/odei_results.csv"
    out_path = "../data/processed/final_results_q1_2026.csv"
    
    print("[INFO] Merging QMPS, ODEI, and AUM into final results...")
    
    df = pd.read_csv(qmps_path)
    df['protocol_id'] = df['protocol_id'].astype(str).str.strip().str.upper()
    
    # 1. Load ODEI
    if os.path.exists(odei_path):
        df_odei = pd.read_csv(odei_path)
        for c in df_odei.columns:
            if c.lower() in ['protocol', 'id', 'name']:
                df_odei.rename(columns={c: 'protocol_id'}, inplace=True)
        df_odei['protocol_id'] = df_odei['protocol_id'].astype(str).str.strip().str.upper()
        df = pd.merge(df, df_odei, on='protocol_id', how='left')
        df['ODEI_count'] = df['ODEI_count'].fillna(0.0)
    else:
        df['ODEI_count'] = 0.0

    # 2. ODEI Mean (Excluding bounded samples)
    bounded_samples = ["PAXG", "USDTB", "TRU"]
    df['is_partial_sample'] = df['protocol_id'].isin(bounded_samples)
    
    valid_odei = df[~df['is_partial_sample']]['ODEI_count']
    if not valid_odei.empty:
        print(f"[STAT] Cross-sectional ODEI_mean (excluding bounded samples): {valid_odei.mean():.4f}")

    # 3. Fallback AUM Imputation (Interval-Censored Midpoint)
    # از آنجا که مقادیر خام در فایل نیستند، ما AUM را از روی امتیاز S_aum مهندسی معکوس می‌کنیم!
    print("[INFO] Raw AUM values missing/pending. Using strict interval-midpoint imputation based on S_aum rubric.")
    
    # Rubric: 20(>$1B), 15($500M-$1B), 10($100M-$500M), 5($10M-$100M), 2(<=$10M)
    impute_map = {
        20: 1.5,    # نقطه تقریبی برای بالای ۱ میلیارد (1.5 میلیارد)
        15: 0.75,   # میانگین ۵۰۰ تا ۱۰۰۰ میلیون (750M)
        10: 0.30,   # میانگین ۱۰۰ تا ۵۰۰ میلیون (300M)
        5:  0.05,   # میانگین ۱۰ تا ۱۰۰ میلیون (50M)
        2:  0.005,  # میانگین زیر ۱۰ میلیون (5M)
    }
    
    # مپ کردن مستقیمِ AUM بر اساس امتیاز قطعی S_aum
    df['AUM_USD_B'] = df['S_aum'].map(impute_map).fillna(0.0)
        
    # 4. Calculate Modeled Exposure (MEC)
    df['Exposure_Ei'] = df['QMPS_eq'] * df['AUM_USD_B']
    df.sort_values(by='Exposure_Ei', ascending=False, inplace=True)
    
    total_exposure = df['Exposure_Ei'].sum()
    if total_exposure <= 0:
        raise ValueError("FATAL: Total exposure is 0.0 even after imputation. Check QMPS scores.")
        
    df['Exposure_Share_Pct'] = (df['Exposure_Ei'] / total_exposure) * 100
    df['Cumulative_MEC_Pct'] = df['Exposure_Share_Pct'].cumsum()
    
    cr3 = df['Exposure_Share_Pct'].head(3).sum()
    cr6 = df['Exposure_Share_Pct'].head(6).sum()
    
    shares = df['Exposure_Ei'] / total_exposure
    hhi = (shares ** 2).sum() * 10000
    
    sorted_shares = np.sort(shares)
    n = len(shares)
    cum_shares = np.cumsum(sorted_shares)
    gini = (n + 1 - 2 * np.sum(cum_shares) / cum_shares[-1]) / n if n > 0 else 0
    
    print("\n=== MODELED EXPOSURE COVERAGE (MEC) & CONCENTRATION ===")
    print(f"Total Modeled Exposure: {total_exposure:,.2f} (Proxy Billions)")
    print(f"Top-3 MEC (Exposure Coverage): {cr3:.1f}%")
    print(f"Top-6 MEC (Exposure Coverage): {cr6:.1f}%")
    print(f"Diagnostics -> Gini: {gini:.4f} | HHI: {hhi:.0f}")
    
    df.to_csv(out_path, index=False)
    print(f"\nSaved final merged results -> {out_path}")

if __name__ == "__main__":
    main()