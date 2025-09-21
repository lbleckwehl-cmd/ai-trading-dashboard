import pandas as pd
import numpy as np

def eval_metrics(trades: pd.DataFrame) -> dict:
    # Expect trades columns: time, equity, pnl
    if trades.empty:
        return dict(pnl=0.0, sharpe=0.0, max_dd=0.0, hit_rate=0.0, profit_factor=0.0)

    pnl_total = trades["pnl"].sum()
    ret = trades["pnl"].copy()
    sharpe = float((ret.mean() / (ret.std() + 1e-9)) * (len(ret) ** 0.5))

    equity = trades["equity"].fillna(0).copy()
    if equity.empty:
        max_dd = 0.0
    else:
        cummax = equity.cummax()
        max_dd = float((cummax - equity).max())

    hit_rate = float((trades["pnl"] > 0).mean())

    gains = trades.loc[trades["pnl"] > 0, "pnl"].sum()
    losses = trades.loc[trades["pnl"] < 0, "pnl"].sum()
    profit_factor = float(gains / (abs(losses) + 1e-9))

    return dict(pnl=float(pnl_total), sharpe=sharpe, max_dd=max_dd, hit_rate=hit_rate, profit_factor=profit_factor)

def daily_metrics(trades: pd.DataFrame, strategy_id: str) -> pd.DataFrame:
    if trades.empty:
        return pd.DataFrame(columns=["date","strategy_id","pnl","sharpe","max_dd","hit_rate","profit_factor"])
    trades["date"] = pd.to_datetime(trades["time"]).dt.date
    groups = []
    for day, df in trades.groupby("date"):
        m = eval_metrics(df)
        m.update(date=str(day), strategy_id=strategy_id))
        groups.append(m)
    return pd.DataFrame(groups)
