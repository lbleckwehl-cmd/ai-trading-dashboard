import pandas as pd
import numpy as np
from dataclasses import dataclass

@dataclass
class RegimeConfig:
    ema_fast: int = 20
    ema_slow: int = 50
    vol_threshold: float = 0.015   # 1.5% realized vol

def realized_vol(returns: pd.Series, window: int = 240) -> float:
    if returns is None or len(returns) < 2:
        return 0.0
    r = returns.dropna().tail(window)
    if len(r) < 2:
        return 0.0
    return float(r.std())

def detect_regime(df: pd.DataFrame, cfg: RegimeConfig) -> str:
    """
    df expects columns: time, close
    returns: 'trend', 'meanrev', or 'noise'
    """
    if df is None or df.empty:
        return "noise"
    p = df["close"].astype(float)
    if len(p) < max(cfg.ema_fast, cfg.ema_slow) + 2:
        return "noise"
    ema_fast = p.ewm(span=cfg.ema_fast, adjust=False).mean()
    ema_slow = p.ewm(span=cfg.ema_slow, adjust=False).mean()
    trend_up = ema_fast.iloc[-1] > ema_slow.iloc[-1]
    returns = p.pct_change().fillna(0.0)
    vol = realized_vol(returns, window=240)
    if vol > cfg.vol_threshold:
        return "trend" if trend_up or not trend_up else "trend"
    # low vol -> mean reversion beneficial
    # if emas are very close, call it noise
    if abs(ema_fast.iloc[-1] - ema_slow.iloc[-1]) / (p.iloc[-1] + 1e-9) < 0.001:
        return "noise"
    return "meanrev"
