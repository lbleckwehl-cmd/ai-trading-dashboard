import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean, pstdev

def _parse_ts(ts_iso: str):
    try:
        if ts_iso.endswith("Z"):
            ts_iso = ts_iso[:-1]
        return datetime.fromisoformat(ts_iso)
    except Exception:
        return None

def load_trades(log_dir="."):
    log_path = Path(log_dir) / "logs" / "trades.jsonl"
    if not log_path.exists():
        return []
    rows = []
    with log_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                row["_ts"] = _parse_ts(row.get("ts_iso",""))
                rows.append(row)
            except Exception:
                continue
    rows.sort(key=lambda r: r.get("_ts") or datetime.min)
    return rows

def pair_trades(rows):
    open_pos = {}
    roundtrips = []
    for r in rows:
        sym = r.get("symbol")
        action = r.get("action")
        side = r.get("side")
        ts = r.get("_ts")
        price = float(r.get("price", 0) or 0)
        qty = float(r.get("qty", 0) or 0)
        if action == "ENTRY":
            open_pos.setdefault(sym, [])
            open_pos[sym].append({"ts": ts, "side": side, "price": price, "qty": qty, "row": r})
        elif action == "EXIT":
            if sym in open_pos and open_pos[sym]:
                entry = open_pos[sym].pop(0)
                if entry["side"] == "buy":
                    pnl = (price - entry["price"]) * entry["qty"]; rtype = "long"
                else:
                    pnl = (entry["price"] - price) * entry["qty"]; rtype = "short"
                roundtrips.append({
                    "symbol": sym,
                    "entry_ts": entry["ts"],
                    "exit_ts": ts,
                    "entry_price": entry["price"],
                    "exit_price": price,
                    "qty": entry["qty"],
                    "pnl_usd": pnl,
                    "type": rtype,
                    "entry_reason": entry["row"].get("reason"),
                    "exit_reason": r.get("reason"),
                    "ai_reasoning": (entry["row"].get("ai_reasoning") or "") + (" | " + (r.get("ai_reasoning") or "") if r.get("ai_reasoning") else ""),
                })
    return roundtrips

from statistics import mean, pstdev
def analyze(roundtrips, max_trades=None, hours=None):
    now = datetime.utcnow()
    rt = list(roundtrips)
    if hours is not None:
        cutoff = now - timedelta(hours=hours)
        rt = [x for x in rt if x["exit_ts"] and x["exit_ts"] >= cutoff]
    if max_trades is not None and len(rt) > max_trades:
        rt = rt[-max_trades:]
    total_pnl = sum(x["pnl_usd"] for x in rt)
    wins = [x for x in rt if x["pnl_usd"] > 0]
    losses = [x for x in rt if x["pnl_usd"] <= 0]
    win_rate = (len(wins) / len(rt)) if rt else 0.0
    avg_win = mean([x["pnl_usd"] for x in wins]) if wins else 0.0
    avg_loss = abs(mean([x["pnl_usd"] for x in losses])) if losses else 0.0
    profit_factor = (sum(x["pnl_usd"] for x in wins) / max(1e-9, abs(sum(x["pnl_usd"] for x in losses)))) if losses else float('inf')
    returns = [x["pnl_usd"] for x in rt]
    vol = pstdev(returns) if len(returns) >= 2 else 0.0
    sharpe_like = (mean(returns)/vol) if vol > 1e-9 else (float('inf') if (returns and mean(returns)>0) else 0.0)
    return {"n_roundtrips": len(rt), "total_pnl_usd": total_pnl, "win_rate": win_rate, "avg_win": avg_win, "avg_loss": avg_loss, "profit_factor": profit_factor, "sharpe_like": sharpe_like, "sample": rt[-10:]}

def review(log_dir=".", max_trades=100, hours=None):
    rows = load_trades(log_dir); rt = pair_trades(rows); return analyze(rt, max_trades=max_trades, hours=hours)
