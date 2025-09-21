import csv, json
from datetime import datetime, timezone
from pathlib import Path
from review_engine import load_trades, pair_trades, analyze

def write_daily_summary(log_dir=".", out_csv="logs/daily_summary.csv"):
    p = Path(log_dir)/"logs"; p.mkdir(exist_ok=True)
    rows = load_trades(log_dir)
    rt = pair_trades(rows)
    stats = analyze(rt, max_trades=None, hours=24)
    out = Path(out_csv)
    exists = out.exists()
    with out.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(["ts_iso","n_roundtrips","total_pnl_usd","win_rate","profit_factor","sharpe_like"])
        w.writerow([datetime.now(timezone.utc).isoformat(), stats["n_roundtrips"], stats["total_pnl_usd"],
                    stats["win_rate"], stats["profit_factor"], stats["sharpe_like"]])
    # also dump json snapshot
    with (p/"daily_summary.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "stats": stats}, ensure_ascii=False)+"\n")
    return stats
