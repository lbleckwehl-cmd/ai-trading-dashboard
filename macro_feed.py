import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_RULES = {
    "FOMC": {"risk_multiplier": 1.8, "atr_mult_add": 0.5, "tp_r_mult_sub": 0.5, "note": "FOMC high vol"},
    "CPI":  {"risk_multiplier": 1.6, "atr_mult_add": 0.4, "tp_r_mult_sub": 0.3, "note": "CPI release"},
    "PPI":  {"risk_multiplier": 1.4, "atr_mult_add": 0.3, "tp_r_mult_sub": 0.2, "note": "PPI release"},
    "NFP":  {"risk_multiplier": 1.7, "atr_mult_add": 0.4, "tp_r_mult_sub": 0.3, "note": "Nonfarm Payrolls"},
    "ECB":  {"risk_multiplier": 1.5, "atr_mult_add": 0.3, "tp_r_mult_sub": 0.2, "note": "ECB rate decision"},
    "BOE":  {"risk_multiplier": 1.5, "atr_mult_add": 0.3, "tp_r_mult_sub": 0.2, "note": "BoE rate decision"},
    "FED_SPEECH":{"risk_multiplier": 1.3, "atr_mult_add": 0.2, "tp_r_mult_sub": 0.1, "note": "Fed speech"},
    "PMI":  {"risk_multiplier": 1.2, "atr_mult_add": 0.1, "tp_r_mult_sub": 0.1, "note": "PMI prints"},
    "GDP":  {"risk_multiplier": 1.3, "atr_mult_add": 0.2, "tp_r_mult_sub": 0.1, "note": "GDP release"},
    "DEFAULT":{"risk_multiplier": 1.0, "atr_mult_add":0.0, "tp_r_mult_sub":0.0, "note":"normal"},
}

def _load_calendar(path: str = "macros.json"):
    p = Path(path)
    if not p.exists(): return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []

def _parse_ts_iso(s: str):
    try:
        if s.endswith("Z"): s = s[:-1]
        return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
    except Exception:
        return None

def upcoming_windows(now_utc: datetime, hours_ahead: int = 6, cal_path: str = "macros.json"):
    events = _load_calendar(cal_path)
    res = []
    for ev in events:
        ts = _parse_ts_iso(ev.get("time_utc","")); 
        if not ts: continue
        if abs((ts - now_utc).total_seconds()) <= hours_ahead*3600:
            ev["_ts"] = ts; res.append(ev)
    res.sort(key=lambda x: x["_ts"])
    return res

def macro_risk_assessment(now_utc: datetime, hours_ahead: int = 6, cal_path: str = "macros.json"):
    window = upcoming_windows(now_utc, hours_ahead, cal_path)
    if not window:
        return {"risk_level": 1.0, "explain": "No major macro events in window", "suggest": {}}
    risk = 1.0; atr_add = 0.0; tp_r_sub = 0.0; notes = []
    for ev in window:
        t = (ev.get("type") or "DEFAULT").upper()
        rule = DEFAULT_RULES.get(t, DEFAULT_RULES["DEFAULT"])
        imp = (ev.get("importance") or "medium").lower()
        w = 1.0 if imp=="medium" else (1.2 if imp=="high" else 0.8)
        risk *= (rule["risk_multiplier"] ** w)
        atr_add += rule["atr_mult_add"] * w
        tp_r_sub += rule["tp_r_mult_sub"] * w
        note = ev.get("note") or rule["note"]
        notes.append(f"{t} ({imp}) @ {ev.get('time_utc')} – {note}")
    explain = "; ".join(notes)
    suggest = {
        "ATR_MULT_add": round(atr_add, 2),
        "TP_R_MULT_sub": round(tp_r_sub, 2),
        "RISK_PER_TRADE_USD_mult": round(1.0 / max(1.0, risk), 2),
        "MAX_TRADES_PER_HOUR_mult": 0.7 if risk > 1.5 else 1.0,
    }
    return {"risk_level": round(risk, 2), "explain": explain, "suggest": suggest}
