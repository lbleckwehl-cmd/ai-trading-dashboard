def parse_weights(spec: str):
    # spec example: "ema_cross:0.5,vwap_revert:0.3,breakout:0.2"
    parts = [p.strip() for p in (spec or "").split(",") if p.strip()]
    out = {}
    for p in parts:
        if ":" in p:
            k, v = p.split(":", 1)
            try:
                out[k.strip()] = float(v.strip())
            except Exception:
                pass
    s = sum(out.values()) or 1.0
    for k in list(out.keys()):
        out[k] = out[k] / s
    return out

def combine_signals(signals: dict, weights: dict):
    # signals example: {"ema_cross": +1/-1/0, "vwap_revert": -1, "breakout": +1}
    score = 0.0
    for k, w in weights.items():
        score += w * float(signals.get(k, 0))
    # return final decision: +1 long, -1 short, 0 flat
    if score > 0.2: return 1
    if score < -0.2: return -1
    return 0
