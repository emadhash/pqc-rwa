import json
import os
import pandas as pd

ABI_DIR = "../data/raw/abi"

records = []

for file in os.listdir(ABI_DIR):

    if not file.endswith(".json"):
        continue

    protocol = file.replace(".json", "")

    with open(os.path.join(ABI_DIR, file), "r") as f:
        raw = json.load(f)

    if raw["status"] != "1":
        continue

    abi = json.loads(raw["result"])

    fnames = []

    for item in abi:
        if item.get("type") == "function":
            fnames.append(item.get("name"))

    proxy = False
    proxy_type = "None"

    if "upgradeTo" in fnames:
        proxy = True

    if "upgradeToAndCall" in fnames:
        proxy = True

    if "implementation" in fnames:
        proxy = True

    if "admin" in fnames:
        proxy_type = "Transparent/UUPS"

    records.append({
        "protocol": protocol,
        "is_proxy": proxy,
        "proxy_type": proxy_type,
        "n_functions": len(fnames)
    })

df = pd.DataFrame(records)

df.to_csv(
    "../data/processed/proxy_analysis.csv",
    index=False
)

print(df)