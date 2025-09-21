import os, pprint, ccxt
from dotenv import load_dotenv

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

bal = ex.fetch_balance()
pprint.pp(bal)
