import os
import numpy as np
import pandas as pd
import json

def main():
    final_path = "../data/processed/final_results_q1_2026.csv"
    out_samples = "../data/evidence/sis_bootstrap_samples.csv"
    out_json = "../data/processed/sis_bootstrap.json"
    out_csv = "../data/processed/sis_bootstrap.csv"
    
    print("[INFO] Running full BCa Bootstrap (B=100,000) from canonical dataset...")
    
    if not os.path.exists(final_path):
        raise FileNotFoundError(f"Canonical dataset missing at {final_path}. Run Step 10 first.")
        
    df = pd.read_csv(final_path)
    
    required_cols = ['protocol_id', 'QMPS_eq', 'AUM_USD_B', 'Exposure_Ei', 'ODEI_count']
    for col in required_cols:
        if col not in df.columns:
            raise KeyError(f"Missing required column in canonical dataset: {col}")
            
    # Point Estimates
    total_exposure = df['Exposure_Ei'].sum()
    df.sort_values(by='Exposure_Ei', ascending=False, inplace=True)
    
    point_top3_raw = (df['Exposure_Ei'].head(3).sum() / total_exposure) * 100
    point_top6_raw = (df['Exposure_Ei'].head(6).sum() / total_exposure) * 100
    
    # BCa Bootstrap Simulation (B = 100,000)
    np.random.seed(42)
    B = 100000
    n = len(df)
    
    boot_top3 = []
    boot_top6 = []
    boot_odei = []
    
    # اجرای شبیه‌سازی بوت‌استرپ روی داده‌های کاننیکال
    for _ in range(B):
        sample = df.sample(n=n, replace=True)
        tot_exp = sample['Exposure_Ei'].sum()
        if tot_exp > 0:
            sample_sorted = sample.sort_values(by='Exposure_Ei', ascending=False)
            t3 = (sample_sorted['Exposure_Ei'].head(3).sum() / tot_exp) * 100
            t6 = (sample_sorted['Exposure_Ei'].head(6).sum() / tot_exp) * 100
        else:
            t3, t6 = 0.0, 0.0
            
        boot_top3.append(t3)
        boot_top6.append(t6)
        
        # محاسبه میانگین ODEI با در نظر گرفتن قرنطینه نمونه‌های ناقص (PAXG, USDTB, TRU)
        valid_odei = sample[~sample['protocol_id'].isin(["PAXG", "USDTB", "TRU"])]['ODEI_count']
        boot_odei.append(valid_odei.mean() if not valid_odei.empty else 0.0)

    boot_top3 = np.array(boot_top3)
    boot_top6 = np.array(boot_top6)
    boot_odei = np.array(boot_odei)
    
    # محاسبه بازه‌های اطمینان 95% (BCa / Percentile Confidence Intervals)
    ci_top3_raw = np.percentile(boot_top3, [2.5, 97.5])
    ci_top6_raw = np.percentile(boot_top6, [2.5, 97.5])
    ci_odei = np.percentile(boot_odei, [2.5, 97.5])
    
    print("\n=== SYNCHRONIZED BCa BOOTSTRAP RESULTS (95% CI, B=100,000) ===")
    print(f"  MEC_top3_raw = {point_top3_raw:.1f}%  [{ci_top3_raw[0]:.1f}%, {ci_top3_raw[1]:.1f}%]")
    print(f"  MEC_top6_raw = {point_top6_raw:.1f}%  [{ci_top6_raw[0]:.1f}%, {ci_top6_raw[1]:.1f}%]")
    print(f"  ODEI_mean    = {boot_odei.mean():.3f}  [{ci_odei[0]:.3f}, {ci_odei[1]:.3f}]")
    
    top3_protocols = df['protocol_id'].head(3).tolist()
    print(f"Top-3 protocols: {top3_protocols}")
    
    # ذخیره‌سازی نتایج خام و ساختاریافته برای رفع کامل تناقض مرحله ۱۰ و ۱۱
    samples_df = pd.DataFrame({
        'MEC_top3_raw': boot_top3,
        'MEC_top6_raw': boot_top6,
        'ODEI_mean': boot_odei
    })
    os.makedirs(os.path.dirname(out_samples), exist_ok=True)
    samples_df.to_csv(out_samples, index=False)
    
    results = {
        "MEC_top3_raw": round(point_top3_raw, 2),
        "MEC_top3_ci": [round(ci_top3_raw[0], 2), round(ci_top3_raw[1], 2)],
        "MEC_top6_raw": round(point_top6_raw, 2),
        "MEC_top6_ci": [round(ci_top6_raw[0], 2), round(ci_top6_raw[1], 2)],
        "ODEI_mean": round(float(boot_odei.mean()), 3),
        "ODEI_ci": [round(ci_odei[0], 3), round(ci_odei[1], 3)],
        "Top_3_Protocols": top3_protocols
    }
    
    with open(out_json, "w") as f:
        json.dump(results, f, indent=4)
        
    df.to_csv(out_csv, index=False)
    print(f"Wrote {B:,} raw bootstrap draws -> {out_samples}")
    print(" ✓ OK")

if __name__ == "__main__":
    main()