import os, csv, requests
from dotenv import load_dotenv
from web3 import Web3

env_path = os.path.join(os.path.dirname(__file__), "../.env")
load_dotenv(env_path)

# لیست RPC های عمومی برای تضمین اتصال
PUBLIC_RPCS = [
    os.getenv("RPC_URL", ""),
    "https://cloudflare-eth.com",
    "https://rpc.ankr.com/eth"
]

EIP1967_IMPL_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"

def get_rpc_url():
    for rpc in PUBLIC_RPCS:
        if not rpc: continue
        try:
            payload = {"jsonrpc": "2.0", "method": "eth_blockNumber", "params": [], "id": 1}
            res = requests.post(rpc, json=payload, timeout=5)
            if res.status_code == 200 and "result" in res.json():
                print(f"Connected to RPC: {rpc}")
                return rpc
        except:
            pass
    return None

def main():
    rpc_url = get_rpc_url()
    if not rpc_url:
        print("ERROR: RPC connection failed on all attempted endpoints.")
        return

    in_path = os.path.join(os.path.dirname(__file__), "../data/evidence/protocol_inventory_raw.csv")
    out_path = os.path.join(os.path.dirname(__file__), "../data/processed/eip1967_proxy_check.csv")

    with open(in_path, "r", encoding="utf-8") as f:
        protocols = list(csv.DictReader(f))

    results = []
    print(f"\n{'Protocol':<10} | {'Status/Error':<30} | {'Implementation Address'}")
    print("-" * 80)

    for p in protocols:
        pid = p["protocol_id"]
        addr = p["contract_address"]
        
        impl_addr = "0x0000000000000000000000000000000000000000"
        is_eip1967 = "False"
        
        if addr.startswith("0x") and addr != "0x0000000000000000000000000000000000000000" and "PENDING" not in addr:
            try:
                # فراخوانی مستقیم و خام از طریق API برای رد شدن از خطاهای سخت‌گیرانه Web3
                payload = {
                    "jsonrpc": "2.0",
                    "method": "eth_getStorageAt",
                    "params": [addr, EIP1967_IMPL_SLOT, "latest"],
                    "id": 1
                }
                res = requests.post(rpc_url, json=payload, timeout=10).json()
                
                if "error" in res:
                    is_eip1967 = f"RPC Error: {res['error'].get('message', 'Unknown')}"
                elif "result" in res:
                    hex_data = res["result"]
                    if hex_data.startswith('0x'):
                        hex_data = hex_data[2:]
                    
                    extracted_addr = "0x" + hex_data[-40:].zfill(40)
                    if extracted_addr != "0x0000000000000000000000000000000000000000":
                        impl_addr = extracted_addr
                        is_eip1967 = "True"
            except Exception as e:
                is_eip1967 = "Request Failed"
        elif "PENDING" in addr:
            is_eip1967 = "No Address"

        results.append({
            "protocol": pid,
            "contract_address": addr,
            "is_eip1967_proxy": is_eip1967,
            "implementation_address": impl_addr
        })
        print(f"{pid:<10} | {str(is_eip1967)[:30]:<30} | {impl_addr}")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["protocol", "contract_address", "is_eip1967_proxy", "implementation_address"])
        writer.writeheader()
        writer.writerows(results)
    
    print(f"\nSaved direct EIP-1967 verifications -> {out_path}")

if __name__ == "__main__":
    main()