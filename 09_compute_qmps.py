import os
import pandas as pd

def main():
    in_path = "../data/evidence/qmps_subscores.csv"
    out_path = "../data/processed/qmps_scores.csv"

    if not os.path.exists(in_path):
        raise FileNotFoundError(f"Missing evidence file: {in_path}. Run step 21 first.")

    df = pd.read_csv(in_path)
    
    # مپ کردن ستون‌ها به نام‌های استاندارد ۴ بُعدی
    col_map = {}
    for c in df.columns:
        cl = c.lower().strip()
        if cl in ['protocol_id', 'protocol', 'id']: col_map[c] = 'protocol_id'
        elif 'dur' in cl: col_map[c] = 'S_dur'
        elif 'aum' in cl: col_map[c] = 'S_aum'
        elif 'comp' in cl or 'migration' in cl: col_map[c] = 'S_comp'
        elif 'gov' in cl: col_map[c] = 'S_gov'
        elif 'exp' in cl: col_map[c] = 'S_exp'
        
    df.rename(columns=col_map, inplace=True)
    active_dims = ['S_dur', 'S_aum', 'S_comp', 'S_gov']
    
    # کنترل داده‌های گمشده بدون تبدیل کورکورانه به صفر
    for d in active_dims + (['S_exp'] if 'S_exp' in df.columns else []):
        df[d] = pd.to_numeric(df[d], errors='coerce')

    missing_mask = df[active_dims].isna().any(axis=1)
    if missing_mask.any():
        raise ValueError("QMPS calculation halted: Missing active subscores found in evidence layer.")

    # محاسبه امتیاز نهایی با ۴ بُعد (مقیاس ۱۰۰)
    df['QMPS_eq'] = 1.25 * df[active_dims].sum(axis=1)

    # محاسبه کران‌های وزنی restricted weights [0.10, 0.40]
    def get_bounds(row):
        vals = sorted([row[d] for d in active_dims]) 
        q_min = 5 * (vals[0]*0.4 + vals[1]*0.4 + vals[2]*0.1 + vals[3]*0.1)
        q_max = 5 * (vals[3]*0.4 + vals[2]*0.4 + vals[1]*0.1 + vals[0]*0.1)
        return pd.Series([q_min, q_max])

    df[['QMPS_min_r', 'QMPS_max_r']] = df.apply(get_bounds, axis=1)
    df['QMPS_range_r'] = df['QMPS_max_r'] - df['QMPS_min_r']

    def get_tier(score):
        if score >= 75: return "Critical"
        if score >= 50: return "High"
        if score >= 25: return "Medium"
        return "Low"

    df['Tier_eq'] = df['QMPS_eq'].apply(get_tier)
    
    df.sort_values(by='QMPS_eq', ascending=False, inplace=True)
    df['QMPS_eq'] = df['QMPS_eq'].round(2)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_csv(out_path, index=False)

    print("=== QMPS SCORES COMPUTED AUTOMATICALLY (4D) ===")
    print(df[['protocol_id'] + active_dims + ['QMPS_eq']].to_string(index=False))
    print(f"\nSaved -> {out_path}")

if __name__ == "__main__":
    main()