import json
import pandas as pd
from tqdm import tqdm
from utils.etherscan import get_abi

inventory = pd.read_csv("../config/protocol_inventory.csv")

for _, row in tqdm(inventory.iterrows(),
                   total=len(inventory)):

    address = row["address"]
    pid = row["protocol_id"]

    result = get_abi(address)

    with open(
            f"../data/raw/abi/{pid}.json",
            "w") as f:

        json.dump(result, f, indent=4)