import os
from flask import Flask, send_from_directory, jsonify, request
from flask_cors import CORS
from pathlib import Path
import pandas as pd, json as jsonlib

APP_ROOT = Path(__file__).parent.resolve()
DATA = (APP_ROOT.parent / "data").resolve()

app = Flask(__name__, static_folder="static", static_url_path="/static")
CORS(app)

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/api/metrics")
def api_metrics():
    p = DATA / "metrics_daily.csv"
    if not p.exists():
        return jsonify({"items": []})
    df = pd.read_csv(p)
    return jsonify({"items": df.to_dict(orient="records")})

@app.route("/api/trades")
def api_trades():
    p = DATA / "trades.csv"
    if not p.exists():
        return jsonify({"items": []})
    df = pd.read_csv(p)
    return jsonify({"items": df.to_dict(orient="records")})

@app.route("/api/proposals")
def api_proposals():
    p = DATA / "proposals.json"
    if not p.exists():
        return jsonify({"proposals": []})
    data = jsonlib.loads(p.read_text(encoding="utf-8"))
    return jsonify(data)

@app.route("/api/audits")
def api_audits():
    p = DATA / "audits.json"
    if not p.exists():
        return jsonify({"items": []})
    data = jsonlib.loads(p.read_text(encoding="utf-8"))
    return jsonify({"items": data})

@app.route("/api/status")
def api_status():
    def exists_nonempty(p): return p.exists() and p.stat().st_size > 0
    trades = DATA / "trades.csv"
    candidates = sorted(DATA.glob("trades_shadow_*.csv"), key=lambda x: x.stat().st_mtime, reverse=True)
    shadow = candidates[0] if candidates else (DATA / "trades_shadow.csv")
    audits = DATA / "audits.json"
    proposals = DATA / "proposals.json"
    state = "baseline"
    if exists_nonempty(proposals): state = "proposals"
    if shadow and exists_nonempty(shadow): state = "shadow"
    if exists_nonempty(audits):
        try:
            data = jsonlib.loads(audits.read_text(encoding="utf-8"))
            last = data[-1] if data else None
            if last and last.get("decision") == "promote": state = "canary"
        except Exception: pass
    ts = {}
    for name, p in [("trades", trades), ("shadow", shadow), ("audits", audits), ("proposals", proposals)]:
        try: ts[name] = int(p.stat().st_mtime) if p and p.exists() else None
        except Exception: ts[name] = None
    return jsonify({"state": state, "timestamps": ts})

# Optional: simple upload endpoints secured by a token
UPLOAD_TOKEN = os.getenv("DASH_UPLOAD_TOKEN", "").strip()

def _check_token(req):
    token = req.headers.get("X-Auth-Token","")
    return UPLOAD_TOKEN and token and token == UPLOAD_TOKEN

@app.route("/api/upload/<name>", methods=["POST"])
def api_upload(name):
    # allow uploading metrics_daily.csv, trades.csv, proposals.json, audits.json, trades_shadow_*.csv
    if not _check_token(request):
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    allowed = {"metrics_daily.csv","trades.csv","proposals.json","audits.json"}
    if not (name in allowed or (name.startswith("trades_shadow_") and name.endswith(".csv")) or name == "trades_shadow.csv"):
        return jsonify({"ok": False, "error": "invalid name"}), 400
    DATA.mkdir(exist_ok=True, parents=True)
    content = request.get_data()
    p = DATA / name
    p.write_bytes(content)
    return jsonify({"ok": True, "path": str(p)}), 200

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8008"))
    app.run(host="0.0.0.0", port=port)
