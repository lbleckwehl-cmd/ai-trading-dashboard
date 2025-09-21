import os, pprint, ccxt
from dotenv import load_dotenv

load_dotenv(r"C:\Bot\Kraken\.env")

ex = ccxt.krakenfutures({
    "apiKey": os.getenv("KRAKEN_FUTURES_API_KEY"),
    "secret": os.getenv("KRAKEN_FUTURES_API_SECRET"),
    "enableRateLimit": True,
})

symbols = ["BTC/USD:USD", "ETH/USD:USD", "SOL/USD:USD"]
markets = ex.load_markets()

print("=== MARKET DETAILS ===")
for s in symbols:
    m = markets.get(s)
    if not m:
        print(s, "-> NOT FOUND")
        continue
    print("\n", s)
    info = {
        "symbol": m.get("symbol"),
        "contractSize": m.get("contractSize"),
        "precision.amount": (m.get("precision") or {}).get("amount"),
        "limits.amount.min": ((m.get("limits") or {}).get("amount") or {}).get("min"),
        "limits.amount.max": ((m.get("limits") or {}).get("amount") or {}).get("max"),
    }
    pprint.pp(info)

print("\n=== BALANCE (flex) ===")
bal = ex.fetch_balance()
try:
    avail = float(bal["info"]["accounts"]["flex"]["currencies"]["USD"]["available"])
except Exception:
    avail = None
pprint.pp({"availableMarginUSD": avail})

print("\n=== MIN ORDER NOTIONAL (computed) ===")
def get_contract_size(m):
    try: return float(m.get("contractSize") or 1.0)
    except: return 1.0
def get_min_amount(m):
    limits = m.get("limits", {}) or {}
    amount = (limits.get("amount", {}) or {}).get("min", 1)
    try: return int(amount)
    except:
        try: return int(float(amount))
        except: return 1

for s in symbols:
    m = markets.get(s)
    if not m: continue
    cs = get_contract_size(m)
    mn = get_min_amount(m)
    min_notional = cs * mn
    print(f"{s}: contractSize={cs}, minAmount={mn}, minNotionalUSD={min_notional}")

print("\n=== TEST MIN ORDER (will place!) ===")
for s in symbols:
    m = markets.get(s)
    if not m: 
        print(s, "skip (no market)")
        continue
    cs = get_contract_size(m)
    mn = get_min_amount(m)
    print(f"Placing {mn} contracts on {s} ...")
    try:
        o = ex.create_order(s, "market", "buy", mn, None, {"reduceOnly": False})
        print("OK:", o.get("id"))
    except Exception as e:
        print("ERROR:", repr(e))
