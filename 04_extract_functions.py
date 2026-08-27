import json
import os
import pandas as pd

ABI_DIR = "../data/raw/abi"

records = []

for file in os.listdir(ABI_DIR):

    if not file.endswith(".json"):
        continue

    protocol = file.replace(".json", "")

    path = os.path.join(ABI_DIR, file)

    try:

        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        if raw["status"] != "1":
            print(f"{protocol}: ABI unavailable")
            continue

        abi = json.loads(raw["result"])

        for item in abi:

            if item.get("type") == "function":

                records.append({
                    "protocol": protocol,
                    "function_name": item.get("name"),
                    "stateMutability":
                        item.get("stateMutability"),
                    "inputs_count":
                        len(item.get("inputs", []))
                })

    except Exception as e:
        print(protocol, e)

df = pd.DataFrame(records)

os.makedirs("../data/processed", exist_ok=True)

df.to_csv(
    "../data/processed/functions.csv",
    index=False
)

print("\nDone.")
print("Functions extracted:", len(df))
print(df.head())