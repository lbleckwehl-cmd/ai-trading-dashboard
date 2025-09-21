import os, pprint, ccxt
from dotenv import load_dotenv

def pick_symbol(markets):
    # bevorzugt BTC/USD, dann ETH/USD, sonst erstes */USD
    preferred = ["BTC/USD", "ETH/USD"]
    for s in preferred:
        if s in markets:
            return s
    for s in sorted(markets.keys()):
        if s.endswith("/USD"):
            return s
    # Fallback: irgend ein Symbol
    return sorted(markets.keys())[0]


load_dotenv(dotenv_path=r"C:\Bot\Kraken\.env")

api_key = os.getenv("KRAKEN_FUTURES_API_KEY")
api_secret = os.getenv("KRAKEN_FUTURES_API_SECRET")
if not api_key or not api_secret:
    raise SystemExit("Fehler: KRAKEN_FUTURES_API_KEY / KRAKEN_FUTURES_API_SECRET fehlen in C:\\Bot\\Kraken\\.env")

ex = ccxt.krakenfutures({
    "apiKey": api_key,
    "secret": api_secret,
    "enableRateLimit": True,
})

markets = ex.load_markets()
symbol = pick_symbol(markets)
m = markets[symbol]

print("Gewähltes Symbol:", symbol)
print("contractSize:", m.get("contractSize"))
print("min amount:", (m.get("limits", {}).get("amount", {}) or {}).get("min"))
print("precision amount:", (m.get("precision", {}) or {}).get("amount"))

print("\nDry-Run Order (wird NICHT gesendet):")
order_params = {"symbol": symbol, "type": "market", "side": "buy", "amount": 1, "params": {"reduceOnly": False}}
pprint.pp(order_params)
