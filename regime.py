def compute_regime(ohlcv, atr_period=14, adx_period=14):
    # naive regime: if last close deviates more than 0.5% from median of last 30 bars -> trend else range
    if not ohlcv or len(ohlcv) < 30:
        return "unknown"
    closes = [c[4] for c in ohlcv[-30:]]
    med = sorted(closes)[len(closes)//2]
    last = closes[-1]
    dev = abs(last - med) / med if med else 0.0
    return "trend" if dev > 0.005 else "range"
