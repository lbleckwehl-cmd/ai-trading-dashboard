import os, time
from datetime import datetime, timezone
from loguru import logger as log
from dotenv import load_dotenv
import ccxt
import pandas as pd
import csv
from pathlib import Path

# =====================
# Helpers
# =====================
def env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name, str(default)).strip().lower()
    return v in ("1", "true", "yes", "y", "on")

def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except Exception:
        return default

def env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except Exception:
        return default

def env_list(name: str, default: str) -> list:
    raw = os.getenv(name)
    if not raw:
        return [s.strip() for s in default.split(",") if s.strip()]
    return [s.strip() for s in raw.split(",") if s.strip()]

# =====================
# Symbol Normalizer
# =====================
def normalize_symbol_for_exchange(exchange, sym: str) -> str:
    sym = sym.strip()
    markets = exchange.markets or {}
    symbols = set(exchange.symbols or [])

    if sym in symbols:
        return sym

    candidates = [sym]
    if exchange.id == "krakenfutures":
        if ":" not in sym and "/" in sym:
            base, quote = sym.split("/", 1)
            candidates.append(f"{base}/{quote}:USD")
            candidates.append(f"{base}/{quote}:USDT")
        if "/" not in sym and ":" not in sym and len(sym) >= 6:
            candidates.append(f"{sym[:3]}/{sym[3:]}:USD")

    for c in candidates:
        if c in symbols:
            return c

    def best_guess():
        base = None
        if "/" in sym:
            base, quote = sym.split("/", 1)
        else:
            for b in ["BTC","ETH","SOL","XRP","ADA","LTC","DOGE","DOT","BNB"]:
                if sym.upper().startswith(b):
                    base = b
                    break
        for m in markets.values():
            u = m.get("symbol")
            if not u:
                continue
        #    info = m.get("info", {})
            m_base = m.get("base")
            m_settle = m.get("settle")
            if not m.get("contract"):
                continue
            if base and m_base and m_base.upper() != base.upper():
                continue
            if m_settle and m_settle.upper() not in ["USD","USDT"]:
                continue
            return u
        return None

    guess = best_guess()
    if guess:
        return guess
    return sym

# =====================
# Exchange Factory
# =====================
def make_exchange(exchange_id: str, paper: bool, api_key: str, api_secret: str):
    aliases = {
        "kraken_futures": "krakenfutures",
        "kraken-derivatives": "krakenfutures"
    }
    exchange_id = aliases.get(exchange_id, exchange_id)

    klass = getattr(ccxt, exchange_id)
    exchange = klass({
        "apiKey": api_key or "",
        "secret": api_secret or "",
        "enableRateLimit": True,
        "timeout": 20000,
    })
    if paper:
        try:
            exchange.set_sandbox_mode(True)
            log.info("[Exchange] PAPER=true -> sandbox_mode enabled")
        except Exception as e:
            log.warning(f"[Exchange] sandbox_mode failed: {e}")
    return exchange

# =====================
# Trades
# =====================
def append_trade_row(path: Path, row: dict):
    write_header = not path.exists()
    with path.open('a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=[
            'timestamp','paper','allow_trading','executed','symbol','side',
            'price','amount','notional_usd','order_id','message'
        ])
        if write_header:
            w.writeheader()
        w.writerow(row)

# =====================
# Main Run Loop
# =====================
def run():
    env_path = os.getenv("ENV_PATH", ".env")
    load_dotenv(dotenv_path=env_path, override=False)
    Path("logs").mkdir(exist_ok=True)
    log.add('logs/bot.log', rotation='5 MB', retention=3, enqueue=True)

    PAPER = env_bool("PAPER", True)
    EXCHANGE = os.getenv("EXCHANGE", "krakenfutures")
    SYMBOLS = env_list("SYMBOLS", "BTC/USD:USD,ETH/USD:USD,SOL/USD:USD")
    TIMEFRAME = os.getenv("TIMEFRAME", "1m")
    LOOKBACK = env_int("LOOKBACK", 400)
    ALLOW_TRADING = env_bool("ALLOW_TRADING", False)

    API_KEY = (os.getenv("API_KEY") or os.getenv("KRAKEN_FUTURES_API_KEY") or "").strip()
    API_SECRET = (os.getenv("API_SECRET") or os.getenv("KRAKEN_FUTURES_API_SECRET") or "").strip()

    log.info(f"[Env] .env loaded from {env_path} (exists={os.path.exists(env_path)})")
    log.info(f"[Env] API_KEY present: {bool(API_KEY)} | API_SECRET present: {bool(API_SECRET)}")

    if ALLOW_TRADING and (not API_KEY or not API_SECRET):
        log.warning("ALLOW_TRADING=true aber keine API Keys gefunden – schalte auf DRY-RUN um.")
        ALLOW_TRADING = False

    exchange = make_exchange(EXCHANGE, PAPER, API_KEY, API_SECRET)

    try:
        markets = exchange.load_markets()
        log.info(f"Loaded {len(markets)} markets.")
    except Exception as e:
        log.error(f"Failed to load markets: {e}")

    while True:
        for s in SYMBOLS:
            try:
                norm = normalize_symbol_for_exchange(exchange, s)
                ticker = exchange.fetch_ticker(norm)
                price = ticker.get("last")
                log.info(f"[{norm}] last={price}")
            except Exception as e:
                log.warning(f"[{s}] ticker error: {e}")
        time.sleep(60)

if __name__ == '__main__':
    try:
        run()
    except KeyboardInterrupt:
        log.info("Stopped by user.")
