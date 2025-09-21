import ccxt, math
from indicators import ema
from indicators import atr_from_ohlcv
from dyn_trading import compute_levels

def backtest(symbol, timeframe="1h", limit=1000, ema_fast=3, ema_slow=9, atr_period=14, atr_mult=2.0, tp_r_mult=2.0, risk_per_trade=10.0):
    ex = ccxt.krakenfutures()
    ohlcv = ex.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    closes = [c[4] for c in ohlcv]
    # ema init
    ef, es = ema(closes, ema_fast), ema(closes, ema_slow)
    pos = None
    pnl = 0.0
    for i in range(max(ema_fast, ema_slow)+atr_period+2, len(ohlcv)):
        price = closes[i]
        signal = "long" if ef[i] > es[i] else "short" if ef[i] < es[i] else None
        if pos:
            if pos["side"]=="long":
                if price <= pos["stop"] or price >= pos["tp"]:
                    pnl += (price - pos["entry"]) * pos["qty"]
                    pos = None
            else:
                if price >= pos["stop"] or price <= pos["tp"]:
                    pnl += (pos["entry"] - price) * pos["qty"]
                    pos = None
        if not pos and signal:
            atr = atr_from_ohlcv(ohlcv[:i+1], atr_period)
            levels = compute_levels(signal, price, atr, atr_mult, tp_r_mult)
            stop_dist = abs(price - levels.stop)
            if stop_dist<=0: continue
            qty = risk_per_trade/stop_dist
            pos = {"side": signal, "entry": price, "qty": qty, "stop": levels.stop, "tp": levels.take_profit}
    return pnl
