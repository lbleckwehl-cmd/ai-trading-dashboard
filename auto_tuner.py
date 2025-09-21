# auto_tuner.py
import os, json, time, csv
from pathlib import Path
from datetime import datetime, timezone
import requests

ROOT = Path(".")
LOGS = ROOT / "logs"
HOURLY = LOGS / "hourly_summary.csv"
TRADES = LOGS / "trades.jsonl"
OUTFILE = ROOT / "params_override.json"
AILOG = LOGS / "ai_tuner.jsonl"

DEFAULTS = {
    "EMA_FAST": 3,
    "EMA_SLOW": 9,
    "ATR_MULT": 2.0,
    "TP_R_MULT": 2.0,
    "FEE_EDGE_MULT": 2.0,
    "MIN_EDGE_USD": 0.05,
    "RANGE_EDGE_MULT": 1.5,
    "MAX_SPREAD_BPS": 0.0010,
    "ORDER_ROUTING": "maker_first",
    "RISK_PER_TRADE_USD": 10.0,
    "RISK_PER_TRADE_USD_BTC": 0.0,
    "RISK_PER_TRADE_USD_ETH": 0.0,
    "RISK_PER_TRADE_USD_SOL": 0.0,
}

def _read_hourly(path: Path, max_rows=48):
    rows = []
    if not path.exists():
        return rows
    import csv
    with path.open(encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            rows.append({
                "hour_start_local": row.get("hour_start_local"),
                "roundtrips": int(float(row.get("roundtrips") or 0)),
                "gross_usd": float(row.get("gross_usd") or 0),
                "fees_usd": float(row.get("fees_usd") or 0),
                "net_usd": float(row.get("net_usd") or 0),
                "win_rate": float(row.get("win_rate") or 0),
                "profit_factor": float(row.get("profit_factor") or 0),
                "symbols": row.get("symbols") or "{}",
            })
    return rows[-max_rows:]

def _read_trades(path: Path, max_rows=50):
    rows = []
    if not path.exists():
        return rows
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                row = json.loads(line)
            except Exception:
                continue
            rows.append({
                "ts_iso": row.get("ts_iso"),
                "symbol": row.get("symbol"),
                "action": row.get("action"),
                "side": row.get("side"),
                "qty": row.get("qty"),
                "price": row.get("price"),
                "fee_usd": row.get("fee_usd"),
                "reason": row.get("reason"),
                "ai_reasoning": row.get("ai_reasoning"),
                "regime": row.get("regime"),
            })
    return rows[-max_rows:]

def _load_current_params(outfile: Path):
    if outfile.exists():
        try:
            return json.loads(outfile.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}

def _merge_conservatively(current: dict, proposed: dict, max_change=0.2):
    out = dict(current)
    for k, v in proposed.items():
        if k not in DEFAULTS:
            continue
        base = out.get(k, DEFAULTS[k])
        if isinstance(base, (int, float)) and isinstance(v, (int, float)):
            if base == 0:
                out[k] = v
            else:
                delta = v - base
                max_delta = abs(base) * max_change
                if delta > max_delta:
                    out[k] = base + max_delta
                elif delta < -max_delta:
                    out[k] = base - max_delta
                else:
                    out[k] = v
        elif isinstance(base, str) and isinstance(v, str):
            if k == "ORDER_ROUTING" and v in ("market", "maker_first"):
                out[k] = v
        else:
            out[k] = v
    return out

def _build_prompt(hourly_rows, recent_trades, current_params):
    return {
        "role": "user",
        "content": (
            "You are a trading strategy tuner. Analyze the hourly PnL and recent trades focusing on fees impact. "
            "Goal: maximize NET PnL after fees and reduce overtrading. "
            "Return ONLY a JSON object named 'params' with updated values for these keys if needed: "
            + ", ".join(DEFAULTS.keys()) + ". "
            "Rules: prefer fewer but higher edge trades; stricter fee filters in ranging sessions; maker-first if spreads narrow; "
            "increase EMA windows slightly in choppy markets; keep changes <=20%. "
            "\n\n"
            f"hourly_last={json.dumps(hourly_rows, ensure_ascii=False)}\n"
            f"trades_last={json.dumps(recent_trades, ensure_ascii=False)}\n"
            f"current_params={json.dumps(current_params or DEFAULTS, ensure_ascii=False)}\n"
            "\nRespond as JSON only, like: {\"params\": {\"EMA_FAST\":5, ...}}"
        )
    }

def _call_openai(prompt_msg: dict):
    api_key = os.getenv("OPENAI_API_KEY") or ""
    model = os.getenv("OPENAI_MODEL", "gpt-5")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY fehlt")
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a careful quantitative trading strategy assistant. Always return strict JSON when asked."},
            prompt_msg
        ],
        "temperature": 0.1,
        "max_tokens": 400,
    }
    r = requests.post(url, headers=headers, json=payload, timeout=30)
    data = r.json()
    if r.status_code != 200:
        raise RuntimeError(f"OpenAI error {r.status_code}: {data}")
    content = data["choices"][0]["message"]["content"]
    return content

def _extract_params(json_text: str):
    try:
        obj = json.loads(json_text)
        return obj.get("params", {})
    except Exception:
        s = json_text.strip()
        if s.startswith("{") and s.endswith("}"):
            try:
                obj = json.loads(s)
                if "params" in obj:
                    return obj["params"]
            except Exception:
                pass
    return {}

def run_once():
    hourly = _read_hourly(HOURLY, max_rows=48)
    trades = _read_trades(TRADES, max_rows=50)
    current = _load_current_params(OUTFILE)
    prompt = _build_prompt(hourly, trades, current)
    raw = _call_openai(prompt)
    proposed = _extract_params(raw)
    if not proposed:
        raise RuntimeError("Kein 'params' JSON im OpenAI-Response gefunden")
    merged = _merge_conservatively(current or DEFAULTS, proposed, max_change=0.2)
    OUTFILE.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    AILOG.parent.mkdir(parents=True, exist_ok=True)
    AILOG.open("a", encoding="utf-8").write(
        json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "proposed": proposed, "merged": merged}, ensure_ascii=False) + "\n"
    )
    return merged

if __name__ == "__main__":
    try:
        newp = run_once()
        print("UPDATED params_override.json")
        print(json.dumps(newp, indent=2))
    except Exception as e:
        print("AUTO-TUNER ERROR:", e)
        raise
