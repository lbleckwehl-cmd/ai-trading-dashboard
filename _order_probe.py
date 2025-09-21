import os, ccxt, pprint
from dotenv import load_dotenv

load_dotenv(r"C:\Bot\Kraken\.env")

ex = ccxt.krakenfutures({
    "apiKey": os.getenv("KRAKEN_FUTURES_API_KEY"),
    "secret": os.getenv("KRAKEN_FUTURES_API_SECRET"),
    "enableRateLimit": True,
})

symbol = "PF_XBTUSD"

# Märkte und Limits holen
markets = ex.load_markets()
m = markets[symbol]
print("Symbol:", symbol)
print("contractSize:", m.get("contractSize"))
print("min amount:", m.get("limits", {}).get("amount", {}).get("min"))

# verfügbare Margin auslesen (flex account)
bal = ex.fetch_balance()
avail = None
try:
    avail = float(bal["info"]["accounts"]["flex"]["currencies"]["USD"]["available"])
except Exception:
    pass
print("availableMargin (USD):", avail)

# Mini-Order: 1 Kontrakt (≈1 USD)
try:
    order = ex.create_order(symbol, "market", "buy", 1, params={"reduceOnly": False})
    pprint.pp(order)
except Exception as e:
    print("ORDER ERROR:", repr(e))
