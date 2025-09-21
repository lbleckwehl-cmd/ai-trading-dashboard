# Beispiel in bot.py

from symbol_utils import normalize_symbol_for_exchange

for sym in CONFIG["SYMBOLS"]:
    s = normalize_symbol_for_exchange(exchange, sym)
    try:
        t = exchange.fetch_ticker(s)
        log.info(f"[{s}] last={t.get('last')}")
    except Exception as e:
        log.warning(f"[{s}] ticker error: {e}")
