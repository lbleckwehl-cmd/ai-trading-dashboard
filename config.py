import os
from dotenv import load_dotenv

load_dotenv()

def _bool(name, default=False):
    v = os.getenv(name)
    if v is None: return default
    return str(v).lower() in ("1","true","yes","on")

def _float(name, default=0.0):
    try: return float(os.getenv(name, default))
    except: return default

def _int(name, default=0):
    try: return int(float(os.getenv(name, default)))
    except: return default

def _symbols():
    s = os.getenv("SYMBOLS", "BTC/USD,ETH/USD,SOL/USD")
    return [x.strip() for x in s.split(",") if x.strip()]

CONFIG = {
    "PAPER": os.getenv("MODE","live") != "live",
    "EXCHANGE": os.getenv("EXCHANGE","kraken_futures"),
    "SYMBOLS_WHITELIST": _symbols(),
    "TIMEFRAME": os.getenv("TIMEFRAME","1m"),
    "LOOKBACK": _int("LOOKBACK", 1000),
    "MAX_NOTIONAL_USDT": _float("MAX_NOTIONAL_USDT", 1.0),
    "MAX_LEVERAGE": _float("MAX_LEVERAGE", 2.0),
    "MAX_TRADES_PER_HOUR": _int("MAX_TRADES_PER_HOUR", 10),
    "COOLDOWN_SECONDS": _int("COOLDOWN_SECONDS", 10),
    "LOG_LEVEL": os.getenv("LOG_LEVEL","INFO"),
}
