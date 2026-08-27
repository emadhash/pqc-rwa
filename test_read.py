import json

with open(
    "data/raw/abi/PAXG.json",
    "r"
) as f:

    data = json.load(f)

print(data["status"])
print(data["message"])

print(data["result"][:500])