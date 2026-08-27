import pandas as pd
import numpy as np
from scipy.stats import spearmanr

def main():
    in_path = "../data/processed/qmps_scores.csv"
    df = pd.read_csv(in_path)
    
    dims = ['S_dur', 'S_aum', 'S_comp', 'S_gov']
    X = df[dims].values
    weights = np.array([0.25, 0.25, 0.25, 0.25])

    # 1. Normalize the decision matrix
    norm_X = X / np.sqrt(np.sum(X**2, axis=0))
    
    # 2. Calculate weighted normalized decision matrix
    V = norm_X * weights
    
    # 3. Determine ideal and negative-ideal solutions (Higher is more urgent for all dims)
    ideal_best = np.max(V, axis=0)
    ideal_worst = np.min(V, axis=0)
    
    # 4. Calculate separation measures
    S_best = np.sqrt(np.sum((V - ideal_best)**2, axis=1))
    S_worst = np.sqrt(np.sum((V - ideal_worst)**2, axis=1))
    
    # 5. Calculate relative closeness to the ideal solution (TOPSIS Score)
    C_i = S_worst / (S_best + S_worst)
    
    df['TOPSIS_Score'] = C_i
    df['rank_topsis'] = df['TOPSIS_Score'].rank(ascending=False, method='min')
    df['rank_qmps'] = df['QMPS_eq'].rank(ascending=False, method='min')
    
    # Spearman correlation between original QMPS rank and TOPSIS rank
    corr, p_val = spearmanr(df['rank_qmps'], df['rank_topsis'])
    
    print("\n=== TOPSIS ROBUSTNESS CHECK (MCDA ALTERNATIVE) ===")
    print(f"Spearman Rank Correlation (QMPS vs TOPSIS): {corr:.4f} (p-value: {p_val:.2e})")
    print("Interpretation: A correlation > 0.90 confirms extreme robustness of the prioritization against algorithmic selection.")
    
    print("\nTop 5 Comparison:")
    top_df = df.sort_values('rank_qmps')[['protocol_id', 'rank_qmps', 'rank_topsis']].head(5)
    print(top_df.to_string(index=False))

if __name__ == "__main__":
    main()