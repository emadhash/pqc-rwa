import os
import pandas as pd
import numpy as np
from scipy.stats import spearmanr, kendalltau

def topk_members(df, rank_col, k):
    boundary_rank = df[rank_col].nsmallest(k).max()
    return set(df.loc[df[rank_col] <= boundary_rank, 'protocol_id'])

def jaccard(a, b):
    return len(a & b) / len(a | b) if (a | b) else np.nan

def compare_rankings(df, col_a, col_b, label_a, label_b):
    rho, p_rho = spearmanr(df[col_a], df[col_b])
    tau, p_tau = kendalltau(df[col_a], df[col_b], variant='b')
    print(f"\n--- {label_a} vs {label_b} ---")
    print(f"Spearman rho  = {rho:.4f} (p = {p_rho:.4g})")
    print(f"Kendall tau-b = {tau:.4f} (p = {p_tau:.4g})")
    
    for k in [3, 6]:
        set_a = topk_members(df, col_a, k)
        set_b = topk_members(df, col_b, k)
        overlap = jaccard(set_a, set_b)
        print(f"Tie-aware Top-{k} Jaccard Overlap: {overlap:.3f}")

def main():
    in_path = "../data/processed/qmps_scores.csv"
    out_path = "../data/processed/qmps_weight_sensitivity.csv"
    
    df = pd.read_csv(in_path)
    dims = ['S_dur', 'S_aum', 'S_comp', 'S_gov']
    X = df[dims].values

    df['rank_eq'] = df['QMPS_eq'].rank(ascending=False, method='min')

    # 1. ENTROPY (Dispersion-based scenario only)
    P = X / X.sum(axis=0)
    P = np.where(P == 0, 1e-9, P)
    e_j = - (1.0 / np.log(len(df))) * np.sum(P * np.log(P), axis=0)
    w_entropy = (1 - e_j) / (1 - e_j).sum()
    df['QMPS_entropy'] = 5 * np.dot(X, w_entropy)
    df['rank_entropy'] = df['QMPS_entropy'].rank(ascending=False, method='min')

    # 2. PCA STRUCTURAL DIAGNOSTIC (Spearman Rank-based)
    corr_matrix, _ = spearmanr(X, axis=0)
    eigvals, eigvecs = np.linalg.eigh(corr_matrix)
    idx = np.argsort(eigvals)[::-1]
    eigvals, eigvecs = eigvals[idx], eigvecs[:, idx]
    pc1 = eigvecs[:, 0]
    if pc1.sum() < 0: pc1 = -pc1
    
    ranked_X = pd.DataFrame(X, columns=dims).rank(axis=0, method='average').values
    df['PC1_score'] = ranked_X @ pc1
    df['rank_pc1'] = df['PC1_score'].rank(ascending=False, method='min')
    
    print(f"\n=== PCA STRUCTURAL DIAGNOSTIC ===")
    print(f"Variance explained by PC1 (Ordinal): {eigvals[0] / np.sum(eigvals) * 100:.1f}%")

    # 3. TOPSIS (Algorithmic Sensitivity)
    norm_X = X / np.sqrt(np.sum(X**2, axis=0))
    V = norm_X * np.array([0.25, 0.25, 0.25, 0.25])
    ideal_best, ideal_worst = np.max(V, axis=0), np.min(V, axis=0)
    S_best = np.sqrt(np.sum((V - ideal_best)**2, axis=1))
    S_worst = np.sqrt(np.sum((V - ideal_worst)**2, axis=1))
    df['TOPSIS_Score'] = S_worst / (S_best + S_worst)
    df['rank_topsis'] = df['TOPSIS_Score'].rank(ascending=False, method='min')

    # 4. DE-AUM RANKING (Double-counting check)
    dims_no_aum = ['S_dur', 'S_comp', 'S_gov']
    df['QMPS_no_aum'] = (100 / (20 * len(dims_no_aum))) * df[dims_no_aum].sum(axis=1)
    df['rank_no_aum'] = df['QMPS_no_aum'].rank(ascending=False, method='min')

    # === RUN COMPARISONS ===
    print("\n=== RANKING CONCORDANCE DIAGNOSTICS ===")
    compare_rankings(df, 'rank_eq', 'rank_topsis', 'QMPS (Equal W.)', 'TOPSIS (Algorithmic Sensitivity)')
    compare_rankings(df, 'rank_eq', 'rank_entropy', 'QMPS (Equal W.)', 'Entropy (Dispersion Scenario)')
    compare_rankings(df, 'rank_eq', 'rank_pc1', 'QMPS (Equal W.)', 'PC1 Score (Structural Alignment)')
    compare_rankings(df, 'rank_eq', 'rank_no_aum', 'QMPS (Equal W.)', 'QMPS without S_aum (Double-count check)')

    df.to_csv(out_path, index=False)
    print(f"\nSaved all sensitivities -> {out_path}")

if __name__ == "__main__":
    main()