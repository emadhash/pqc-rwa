import os, json, time, requests
from datetime import datetime, timezone
from dotenv import load_dotenv

# مسیریابی دقیق برای پیدا کردن فایل .env
env_path = os.path.join(os.path.dirname(__file__), "../.env")
load_dotenv(env_path)

API_KEY = os.getenv("ETHERSCAN_API_KEY", "")
if not API_KEY:
    print("ERROR: ETHERSCAN_API_KEY not found in .env")
    exit()

TARGET_PID = "TRU"
TARGET_ADDR = "0x4C19596f5aAfF459fA38B0f7eD92F11AE6543784"
OUT_PATH = os.path.join(os.path.dirname(__file__), f"../data/raw/transactions/{TARGET_PID}.json")

Q1_START = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
Q1_END = int(datetime(2026, 3, 31, 23, 59, 59, tzinfo=timezone.utc).timestamp())

def get_block(ts, closest):
    url = f"https://api.etherscan.io/v2/api?chainid=1&module=block&action=getblocknobytime&timestamp={ts}&closest={closest}&apikey={API_KEY}"
    res = requests.get(url).json()
    if res.get("status") == "1":
        return int(res["result"])
    raise ValueError(f"Etherscan API Error: {res.get('result', res)}")

def main():
    print(f"Downloading {TARGET_PID} ({TARGET_ADDR})...")
    b_start = get_block(Q1_START, "after")
    time.sleep(0.3)
    b_end = get_block(Q1_END, "before")
    
    all_txs = []
    page = 1
    while True:
        url = f"https://api.etherscan.io/v2/api?chainid=1&module=account&action=txlist&address={TARGET_ADDR}&startblock={b_start}&endblock={b_end}&page={page}&offset=10000&sort=asc&apikey={API_KEY}"
        res = requests.get(url).json()
        if res.get("status") != "1":
            break
        batch = res["result"]
        all_txs.extend(batch)
        print(f"  Page {page}: fetched {len(batch)} txs")
        if len(batch) < 10000:
            break
        page += 1
        time.sleep(0.3)
        
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump({"status": "1" if all_txs else "0", "message": "OK", "result": all_txs}, f, indent=2)
    
    print(f"\nTotal Q1 txs for {TARGET_PID}: {len(all_txs)}. Saved to {OUT_PATH}")

if __name__ == "__main__":
    main()