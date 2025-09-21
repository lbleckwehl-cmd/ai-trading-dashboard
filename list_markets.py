import os, ccxt
from dotenv import load_dotenv

load_dotenv(dotenv_path=r"C:\Bot\Kraken\.env")
ex = ccxt.krakenfutures({
    "apiKey": os.getenv("KRAKEN_FUTURES_API_KEY"),
    "secret": os.getenv("KRAKEN_FUTURES_API_SECRET"),
    "enableRateLimit": True,
})
markets = ex.load_markets()
print("Verfügbare Märkte:")
for sym in sorted(markets.keys()):
    print(sym)
