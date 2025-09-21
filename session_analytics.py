import json, csv
from datetime import datetime, timezone
from pathlib import Path

def write_hourly_summary(root="."):
    log_dir = Path(root) / "logs"
    trades_file = log_dir / "trades.jsonl"
    out_csv = log_dir / "hourly_summary.csv"
    rows = []
    if trades_file.exists():
        with trades_file.open(encoding="utf-8") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except:
                    pass
    # group by hour UTC
    by_hour = {}
    for r in rows:
        ts = r.get("ts_iso")
        if not ts: continue
        try:
            dt = datetime.fromisoformat(ts.replace("Z","+00:00"))
        except:
            continue
        hour = dt.replace(minute=0, second=0, microsecond=0).isoformat()
        g = by_hour.setdefault(hour, {"gross_usd":0.0,"fees_usd":0.0,"wins":0,"losses":0,"count":0})
        # estimate PnL only for EXIT rows if present (here demo: fee sum)
        g["fees_usd"] += float(r.get("fee_usd",0.0))
        g["count"] += 1
    # write csv
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["hour_start_local","gross_usd","fees_usd","net_usd","win_rate","profit_factor"])
        w.writeheader()
        for hour, g in sorted(by_hour.items()):
            net = g["gross_usd"] - g["fees_usd"]
            win_rate = 0.0
            pf = 0.0
            w.writerow({
                "hour_start_local": hour,
                "gross_usd": f"{g['gross_usd']:.4f}",
                "fees_usd": f"{g['fees_usd']:.4f}",
                "net_usd": f"{net:.4f}",
                "win_rate": f"{win_rate:.4f}",
                "profit_factor": f"{pf:.4f}",
            })
