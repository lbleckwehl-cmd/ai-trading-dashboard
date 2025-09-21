import streamlit as st
import pandas as pd
import json
from pathlib import Path
from datetime import datetime

st.set_page_config(page_title="AI Trading Bot — Streamlit", layout="wide")

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)

def load_json(p: Path, default):
    try:
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default

def load_csv(p: Path, default_cols=None):
    try:
        if p.exists():
            return pd.read_csv(p)
    except Exception:
        pass
    return pd.DataFrame(columns=default_cols or [])

# Sidebar
st.sidebar.title("Einstellungen")
mode = st.sidebar.selectbox("Modus", ["Paper", "Live"])  # Anzeigezweck
timeframe = st.sidebar.selectbox("Timeframe", ["1m","5m","15m","1h","4h"], index=0)
lookback = st.sidebar.number_input("Lookback", min_value=100, max_value=5000, value=400, step=50)
trading_active = st.sidebar.checkbox("Trading aktiv", value=True)

# Header
st.title("AI Trading Bot — Dashboard (Streamlit)")
st.caption("Lädt Daten aus dem Ordner ./data")

# Config box
cols = st.columns(4)
cols[0].metric("Mode", mode)
cols[1].metric("Timeframe", timeframe)
cols[2].metric("Lookback", lookback)
cols[3].metric("Trading aktiv", "JA" if trading_active else "NEIN")

# Markets overview
markets = load_json(DATA / "markets.json", {"exchange":"krakenfutures","symbols":[]})
st.subheader("Marktübersicht")
st.write(f"**Exchange verbunden:** {markets.get('exchange','krakenfutures')} — **Märkte geladen:** {len(markets.get('symbols', []))}")
symbols = markets.get("symbols", ["BTC/USD:USD","ETH/USD:USD","SOL/USD:USD"])

# AI Summary
st.subheader("AI Summary")
ai_summary_p = DATA / "ai_summary.txt"
if ai_summary_p.exists():
    st.info(ai_summary_p.read_text(encoding="utf-8"))
else:
    st.write("Noch keine AI-Zusammenfassung vorhanden oder AI ist deaktiviert.")

# Chart
st.subheader("Preis + EMAs")
symbol = st.selectbox("Symbol für Chart", options=symbols, index=0)
def sanitize_symbol(sym: str) -> str:
    return sym.replace("/", "_").replace(":", "_").replace("-", "_")

ohlcv_file = DATA / "ohlcv" / f"{sanitize_symbol(symbol)}_{timeframe}.csv"
df = load_csv(ohlcv_file, default_cols=["time","open","high","low","close","volume"])
if not df.empty:
    df["time"] = pd.to_datetime(df["time"])
    # simple EMAs
    span_fast, span_slow = 9, 21
    df["ema_fast"] = df["close"].ewm(span=span_fast, adjust=False).mean()
    df["ema_slow"] = df["close"].ewm(span=span_slow, adjust=False).mean()
    st.line_chart(df.set_index("time")[["close","ema_fast","ema_slow"]])
else:
    st.warning(f"Keine OHLCV Daten gefunden unter: {ohlcv_file}")

# Trades & PnL
st.subheader("Trades & PnL")
trades = load_csv(DATA / "trades.csv", default_cols=["time","symbol","side","qty","price","pnl","equity","fee"])
realized = float(trades["pnl"].sum()) if "pnl" in trades else 0.0
st.metric("Realized PnL", f"{realized:.4f} USD")
positions = load_json(DATA / "positions.json", [])
c1, c2 = st.columns(2)
with c1:
    st.markdown("**Trades (letzte 200):**")
    st.dataframe(trades.tail(200), use_container_width=True, height=360)
with c2:
    st.markdown("**Positionsübersicht:**")
    if isinstance(positions, dict) and "positions" in positions:
        positions = positions["positions"]
    st.dataframe(pd.DataFrame(positions), use_container_width=True, height=360)

# Live Logs
st.subheader("Live Logs")
log_file = Path(__file__).parent / "logs" / "bot.log"
if log_file.exists():
    with st.expander("logs/bot.log (tail)"):
        lines = log_file.read_text(encoding="utf-8").splitlines()[-300:]
        st.code("\n".join(lines), language="")
else:
    st.caption("Noch keine Logdatei vorhanden (logs/bot.log).")

st.caption("Hinweis: Das Dashboard steuert den Bot nicht. Starte den Bot separat.")
