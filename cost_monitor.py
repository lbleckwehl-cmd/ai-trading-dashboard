import pandas as pd

def fee_burden_ratio(trades: pd.DataFrame, window: int = 200):
    if trades is None or trades.empty or "fee" not in trades or "pnl" not in trades:
        return 0.0
    df = trades.tail(window)
    fees = df["fee"].abs().sum()
    pnl = df["pnl"].sum()
    if pnl <= 0:
        return 1.0  # fees dominate if pnl <= 0
    return float(fees / pnl)

def should_reduce_trading(fee_to_pnl: float, max_ratio: float = 0.25) -> bool:
    return fee_to_pnl > max_ratio
