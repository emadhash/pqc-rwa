import json
import pandas as pd
from tqdm import tqdm
from utils.etherscan import get_source

inventory = pd.read_csv("../config/protocol_inventory.csv")

for _, row in tqdm(inventory.iterrows(),
                   total=len(inventory)):

    pid = row["protocol_id"]
    address = row["address"]

    result = get_source(address)

    with open(
            f"../data/raw/sourcecode/{pid}.json",
            "w") as f:

        json.dump(result, f, indent=4)