# symbol_utils.py

def normalize_symbol_for_exchange(exchange, sym: str) -> str:
    """
    Normalisiert ein Symbol für ccxt unified markets.
    Speziell für krakenfutures werden fehlende Settlements ergänzt
    und es wird ein Fallback auf die exakten Market IDs versucht.
    """
    sym = sym.strip()
    markets = exchange.markets or {}
    symbols = set(exchange.symbols or [])

    # 1. Wenn das Symbol schon existiert, direkt zurück
    if sym in symbols:
        return sym

    # 2. Kraken Futures braucht oft ein Settlement Suffix
    #    Aus 'BTC/USD' wird 'BTC/USD:USD'
    candidates = [sym]
    if exchange.id == "krakenfutures":
        if ":" not in sym and "/" in sym:
            base, quote = sym.split("/", 1)
            candidates.append(f"{base}/{quote}:USD")      # BTC/USD:USD
            candidates.append(f"{base}/{quote}:USDT")     # BTC/USD:USDT

        # einige User geben nur 'BTCUSD'
        if "/" not in sym and ":" not in sym and len(sym) >= 6:
            # primitive Heuristik
            candidates.append(f"{sym[:3]}/{sym[3:]}:USD")  # BTC/USD:USD

    # 3. Prüfe Kandidaten direkt gegen unified symbols
    for c in candidates:
        if c in symbols:
            return c

    # 4. Fallback. Suche nach Base und Quote in markets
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

    # 5. Wenn gar nichts passt, gib das Original zurück
    return sym
