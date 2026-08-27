import json

with open(
        "data/raw/transactions/PAXG.json",
        "r") as f:

    tx = json.load(f)

print(tx["status"])
print(len(tx["result"]))

print(tx["result"][0])