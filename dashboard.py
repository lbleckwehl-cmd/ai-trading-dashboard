
import os
from datetime import datetime, timezone
from dotenv import dotenv_values
import ccxt
import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
import glob

st.set_page_config(page_title="Kraken Futures Bot Dashboard", layout="wide")

# -------- helpers --------
def env_bool(s, default=False):
    if s is None:
        return default
    return str(s).strip().lower() in ("1", "true", "yes", "y", "on")

def load_env():
    # Merge .env.config + .env.keys, then .env (legacy)
    cfg_path = os.getenv("ENV_CONFIG_PATH", ".env.config")
    keys_path = os.getenv("ENV_KEYS_PATH", ".env.keys")
    cfg = {}
    if os.path.exists(cfg_path):
        cfg.update(dotenv_values(cfg_path))
    if os.path.exists(keys_path):
        cfg.update(dotenv_values(keys_path))
    if os.path.exists(".env"):
        cfg.update(dotenv_values(".env"))
    return cfg, (cfg_path, keys_path)

def normalize_exchange_id(x: str) -> str:
    return x.replace("_", "").replace("-", "").lower()

def make_exchange(exchange_id: str, paper: bool, api_key: str, api_secret: str):
    klass = getattr(ccxt, exchange_id)
    exchange = klass({
        "apiKey": api_key or "",
        "secret": api_secret or "",
        "enableRateLimit": True,
        "timeout": 20000,
    })
    if paper:
        try:
            exchange.set_sandbox_mode(True)
        except Exception as e:
            # Fallback: set demo base (ccxt adds /api/v3)
            try:
                if hasattr(exchange, "urls") and isinstance(exchange.urls, dict):
                    api = exchange.urls.get("api", {})
                    demo_base = "https://demo-futures.kraken.com/derivatives"
                    api["public"] = demo_base
                    api["private"] = demo_base
                    exchange.urls["api"] = api
            except Exception as e2:
                st.warning(f"Sandbox setup failed: {e}; fallback failed: {e2}")
    return exchange

def parse_symbols(raw, default):
    if not raw:
        raw = default
    return [s.strip() for s in str(raw).split(",") if s.strip()]

def fetch_ohlcv_df(ex, symbol, timeframe, limit):
    ohlcv = ex.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = pd.DataFrame(ohlcv, columns=["ts", "open", "high", "low", "close", "volume"])
    df["ts"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    return df

def ema(df, span):
    return df["close"].ewm(span=span, adjust=False).mean()

# ===== PnL helpers =====
def compute_pnl(trades: pd.DataFrame, prices: dict):
    # Ensure expected columns
    df = trades.copy()
    if df.empty:
        return pd.DataFrame(columns=["symbol","position","avg_price","mark","unrealized","realized"]), {"unrealized":0.0,"realized":0.0}
    # Cast
    for col in ["price","amount","notional_usd"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    # Filter to executed True
    if "executed" in df.columns:
        df = df[df["executed"] == "True"]
    df = df.sort_values("timestamp")
    results = []
    totals = {"unrealized":0.0, "realized":0.0}
    for sym, g in df.groupby("symbol"):
        pos = 0.0
        avg = 0.0
        realized = 0.0
        for _, r in g.iterrows():
            side = r.get("side")
            qty = float(r.get("amount", 0.0) or 0.0)
            px = float(r.get("price", 0.0) or 0.0)
            if side == "buy":
                if pos < 0:  # covering short
                    cover = min(qty, -pos)
                    realized += (avg - px) * cover
                    pos += cover
                    qty -= cover
                if qty > 0:
                    new_notional = pos*avg + qty*px
                    pos += qty
                    avg = new_notional/pos if pos != 0 else 0.0
            elif side == "sell":
                if pos > 0:  # reducing long
                    reduce = min(qty, pos)
                    realized += (px - avg) * reduce
                    pos -= reduce
                    qty -= reduce
                if qty > 0:
                    new_notional = (-pos)*avg + qty*px if pos < 0 else qty*px
                    pos -= qty
                    avg = new_notional/(-pos) if pos != 0 else 0.0
        mark = prices.get(sym)
        unreal = 0.0
        if mark is not None and pos != 0:
            if pos > 0:
                unreal = (mark - avg) * pos
            else:
                unreal = (avg - mark) * (-pos)
        results.append({"symbol": sym, "position": pos, "avg_price": avg, "mark": mark, "unrealized": unreal, "realized": realized})
        totals["unrealized"] += unreal
        totals["realized"] += realized
    res_df = pd.DataFrame(results)
    return res_df, totals

# ===== Log Tail =====
def tail_file(path, max_lines=2000):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()[-max_lines:]
        return "".join(lines)
    except Exception as e:
        return f"(log not available: {e})"

# -------- app --------
st.title("📈 Kraken Futures Bot Dashboard")

cfg, paths = load_env()
st.caption(f"Konfiguration geladen aus: **{paths[0]}**, **{paths[1]}** (plus .env-Fallback falls vorhanden)")

PAPER = env_bool(cfg.get("PAPER", "true"), True)
EXCHANGE = normalize_exchange_id(cfg.get("EXCHANGE", "krakenfutures"))
SYMBOLS = parse_symbols(cfg.get("SYMBOLS"), "BTC/USD:USD,ETH/USD:USD,SOL/USD:USD")
TIMEFRAME = cfg.get("TIMEFRAME", "1m")
LOOKBACK = int(cfg.get("LOOKBACK", "400"))
MAX_NOTIONAL_USD = float(cfg.get("MAX_NOTIONAL_USD", "5"))
MAX_LEVERAGE = float(cfg.get("MAX_LEVERAGE", "2"))
MAX_TRADES_PER_HOUR = int(cfg.get("MAX_TRADES_PER_HOUR", "5"))
COOLDOWN_SECONDS = int(cfg.get("COOLDOWN_SECONDS", "10"))
EMA_FAST = int(cfg.get("EMA_FAST", "9"))
EMA_SLOW = int(cfg.get("EMA_SLOW", "21"))
COOL_DOWN_BARS = int(cfg.get("COOL_DOWN_BARS", "2"))
ALLOW_TRADING = env_bool(cfg.get("ALLOW_TRADING", "false"), False)

with st.container():
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Mode", "Paper" if PAPER else "Live")
    c2.metric("Timeframe", TIMEFRAME)
    c3.metric("Lookback", LOOKBACK)
    c4.metric("Trading aktiv", "JA" if ALLOW_TRADING else "NEIN")

with st.expander("Konfiguration ansehen"):
    st.json({
        "EXCHANGE": EXCHANGE,
        "SYMBOLS": SYMBOLS,
        "RISK_CAPS": {
            "MAX_NOTIONAL_USD": MAX_NOTIONAL_USD,
            "MAX_LEVERAGE": MAX_LEVERAGE,
            "MAX_TRADES_PER_HOUR": MAX_TRADES_PER_HOUR,
            "COOLDOWN_SECONDS": COOLDOWN_SECONDS,
        },
        "STRATEGY": {
            "EMA_FAST": EMA_FAST, "EMA_SLOW": EMA_SLOW, "COOL_DOWN_BARS": COOL_DOWN_BARS
        },
        "ALLOW_TRADING": ALLOW_TRADING,
    })

# Exchange
API_KEY = cfg.get("API_KEY", "")
API_SECRET = cfg.get("API_SECRET", "")
try:
    ex = make_exchange(EXCHANGE, PAPER, API_KEY, API_SECRET)
    markets = ex.load_markets()
    st.success(f"Exchange verbunden: {EXCHANGE} — Märkte geladen: {len(markets)}")
except Exception as e:
    st.error(f"Exchange-Initialisierung fehlgeschlagen: {e}")
    st.stop()

# Ticker Table
rows = []
for s in SYMBOLS:
    try:
        t = ex.fetch_ticker(s)
        rows.append({
            "Symbol": s,
            "Last": t.get("last"),
            "Bid": t.get("bid"),
            "Ask": t.get("ask"),
            "24h Change %": t.get("percentage"),
            "24h Volume": t.get("baseVolume"),
            "Time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        })
    except Exception as e:
        rows.append({"Symbol": s, "Last": None, "Bid": None, "Ask": None, "24h Change %": None, "24h Volume": None, "Time": "n/a"})
        st.warning(f"Ticker für {s} nicht verfügbar: {e}")

st.subheader("Marktübersicht")
st.dataframe(pd.DataFrame(rows), use_container_width=True)

# AI Summary section
st.subheader("AI Summary")
latest = None
try:
    files = sorted(glob.glob("ai_reports/*.md"))
    if files:
        latest = files[-1]
except Exception:
    latest = None
if latest:
    with open(latest, "r", encoding="utf-8") as f:
        st.markdown(f.read())
else:
    st.info("Noch keine AI-Zusammenfassung vorhanden oder AI ist deaktiviert.")

# Chart for first symbol with EMAs
if SYMBOLS:
    sym = st.selectbox("Symbol für Chart", SYMBOLS, index=0)
    try:
        df = fetch_ohlcv_df(ex, sym, TIMEFRAME, min(LOOKBACK, 400))
        df["ema_fast"] = ema(df, EMA_FAST)
        df["ema_slow"] = ema(df, EMA_SLOW)

        # --- Stabilisieren & Fensterwahl ---
        df = df.dropna()  # entferne NaNs der EMAs
        win = st.slider("Kerzen im Chart", min_value=50, max_value=min(LOOKBACK, 400), value=min(200, LOOKBACK), step=10)
        dfw = df.tail(win)

        st.subheader(f"Preis + EMAs ({sym})")
        fig, ax = plt.subplots()
        ax.plot(dfw["ts"], dfw["close"], label="Close")
        ax.plot(dfw["ts"], dfw["ema_fast"], label=f"EMA {EMA_FAST}")
        ax.plot(dfw["ts"], dfw["ema_slow"], label=f"EMA {EMA_SLOW}")

        # Dynamische Y-Achse mit Puffer
        ymin = dfw["close"].min()
        ymax = dfw["close"].max()
        pad = (ymax - ymin) * 0.05 if ymax > ymin else max(1.0, ymin * 0.01)
        ax.set_ylim(ymin - pad, ymax + pad)

        ax.set_xlabel("Zeit")
        ax.set_ylabel("Preis")
        ax.legend()
        st.pyplot(fig, clear_figure=True)
    except Exception as e:
        st.error(f"Konnte Chartdaten nicht laden: {e}")

st.subheader("Trades & PnL")
trades_path = "trades.csv"
prices = {}
for s in SYMBOLS:
    try:
        t = ex.fetch_ticker(s)
        prices[s] = t.get("last")
    except Exception:
        prices[s] = None

if os.path.exists(trades_path):
    tdf = pd.read_csv(trades_path)
    st.write("Trades (letzte 200 Zeilen):")
    st.dataframe(tdf.tail(200), use_container_width=True)
    pnl_df, totals = compute_pnl(tdf, prices)
    st.write("Positionsübersicht:")
    st.dataframe(pnl_df, use_container_width=True)
    st.metric("Realized PnL", f"{totals['realized']:.4f} USD")
    st.metric("Unrealized PnL (Mark)", f"{totals['unrealized']:.4f} USD")
else:
    st.info("Noch keine trades.csv gefunden. Bei ALLOW_TRADING=True werden echte Orders geloggt.")

# Live Log Viewer
st.subheader("Live Logs")
log_text = tail_file("logs/bot.log", max_lines=1000)
st.text_area("logs/bot.log (tail)", value=log_text, height=300)

st.markdown("---")
st.caption("Hinweis: Das Dashboard steuert den Bot nicht direkt. Starte den Bot separat mit `python bot.py`.")
