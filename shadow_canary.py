# shadow_canary.py — standalone orchestrator
# - liest baseline trades (data/trades.csv) und Shadow trades (neuestes data/trades_shadow_*.csv oder data/trades_shadow.csv)
# - berechnet einfache Metriken und entscheidet Promotion via Gates
# - schreibt Entscheidung nach data/audits.json

import json, time
from pathlib import Path

try:
    import pandas as pd
except Exception:
    raise RuntimeError("pandas wird benötigt für shadow_canary.py")

# ---- Fallback Metriken, falls evaluator / governor nicht importierbar sind ----
def _eval_metrics(trades: 'pd.DataFrame') -> dict:
    if trades is None or trades.empty:
        return dict(pnl=0.0, sharpe=0.0, max_dd=0.0, hit_rate=0.0, profit_factor=0.0)
    pnl_total = float(trades.get("pnl", 0).sum() if "pnl" in trades else 0.0)
    ret = trades["pnl"] if "pnl" in trades else None
    if ret is None or ret.std() == 0 or len(ret) == 0:
        sharpe = 0.0
    else:
        sharpe = float((ret.mean() / (ret.std() + 1e-9)) * (len(ret) ** 0.5))

    equity = trades["equity"] if "equity" in trades else None
    if equity is None or len(equity) == 0:
        max_dd = 0.0
    else:
        max_dd = float((equity.cummax() - equity).max())

    hit_rate = float((trades["pnl"] > 0).mean()) if "pnl" in trades else 0.0
    gains = trades.loc[trades.get("pnl", 0) > 0, "pnl"].sum() if "pnl" in trades else 0.0
    losses = trades.loc[trades.get("pnl", 0) < 0, "pnl"].sum() if "pnl" in trades else 0.0
    profit_factor = float(gains / (abs(losses) + 1e-9))
    return dict(pnl=pnl_total, sharpe=sharpe, max_dd=max_dd, hit_rate=hit_rate, profit_factor=profit_factor)

def _pass_gates(new: dict, old: dict):
    if new.get("sharpe", 0) < old.get("sharpe", 0) + 0.15:
        return False, "sharpe"
    if new.get("max_dd", 1) > old.get("max_dd", 1) * 1.10:
        return False, "drawdown"
    if new.get("profit_factor", 0) < max(1.2, old.get("profit_factor", 0)):
        return False, "profit_factor"
    return True, "ok"

# Versuche ggf. echte Module zu laden (optional)
try:
    from evaluator import eval_metrics as eval_metrics_real  # type: ignore
    eval_metrics = eval_metrics_real
except Exception:
    eval_metrics = _eval_metrics

try:
    from governor import pass_gates as pass_gates_real  # type: ignore
    pass_gates = pass_gates_real
except Exception:
    pass_gates = _pass_gates

DATA = Path("data")
DATA.mkdir(exist_ok=True)

def _load_json(p: Path, default):
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return default

def _save_json(p: Path, obj):
    p.write_text(json.dumps(obj, indent=2), encoding="utf-8")

def _latest_shadow_file():
    shadows = list(DATA.glob("trades_shadow_*.csv"))
    if not shadows:
        p = DATA / "trades_shadow.csv"
        return p if p.exists() else None
    return max(shadows, key=lambda p: p.stat().st_mtime)

def orchestrate_once():
    baseline_trades_p = DATA / "trades.csv"
    shadow_trades_p = _latest_shadow_file()

    baseline = pd.read_csv(baseline_trades_p) if baseline_trades_p.exists() else pd.DataFrame(columns=["time","equity","pnl"])
    shadow = pd.read_csv(shadow_trades_p) if shadow_trades_p and shadow_trades_p.exists() else pd.DataFrame(columns=["time","equity","pnl"])

    old = eval_metrics(baseline)
    new = eval_metrics(shadow)

    ok, reason = pass_gates(new, old)
    audits_p = DATA / "audits.json"
    audits = _load_json(audits_p, [])
    entry = dict(ts=time.time(), decision="promote" if ok else "reject", reason=reason, old=old, new=new)
    audits.append(entry)
    _save_json(audits_p, audits)
    return ok, reason

if __name__ == "__main__":
    ok, why = orchestrate_once()
    print("Promotion:", ok, "| reason:", why)
