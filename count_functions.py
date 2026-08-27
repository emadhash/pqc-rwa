import pandas as pd

df = pd.read_csv(
    "data/processed/functions.csv"
)

summary = (
    df.groupby("protocol")
      .size()
      .reset_index(name="n_functions")
      .sort_values(
            "n_functions",
            ascending=False
      )
)

print(summary)

summary.to_csv(
    "data/processed/function_counts.csv",
    index=False
)