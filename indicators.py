def atr_from_ohlcv(ohlcv, period=14):
    if not ohlcv or len(ohlcv) < period+1:
        return None
    trs = []
    for i in range(1, len(ohlcv)):
        _, o, h, l, c, _ = ohlcv[i]
        _, po, ph, pl, pc, _ = ohlcv[i-1]
        tr = max(h-l, abs(h-pc), abs(l-pc))
        trs.append(tr)
    trs = trs[-period:]
    return sum(trs)/len(trs) if trs else None
