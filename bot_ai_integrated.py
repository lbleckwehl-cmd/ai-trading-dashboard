import os, time, json, csv, math
from datetime import datetime, timezone
from pathlib import Path
from loguru import logger as log
from dotenv import load_dotenv
import ccxt
import pandas as pd

# === Paths ===
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
Path("logs").mkdir(exist_ok=True)

TRADES_CSV = DATA_DIR / "trades.csv"
TRADES_SHADOW_CSV = DATA_DIR / "trades_shadow.csv"
METRICS_CSV = DATA_DIR / "metrics_daily.csv"
PROPOSALS_JSON = DATA_DIR / "proposals.json"
STATE_PARAMS = DATA_DIR / "current_params.json"

# =====================
# Helpers
# =====================
def env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name, str(default)).strip().lower()
    return v in ("1", "true", "yes", "y", "on")

def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except Exception:
        return default

def env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except Exception:
        return default

def env_list(name: str, default: str) -> list:
    raw = os.getenv(name)
    if not raw:
        return [s.strip() for s in default.split(",") if s.strip()]
    return [s.strip() for s in raw.split(",") if s.strip()]

# =====================
# Symbol Normalizer
# =====================
def normalize_symbol_for_exchange(exchange, sym: str) -> str:
    sym = sym.strip()
    markets = exchange.markets or {}
    symbols = set(exchange.symbols or [])

    if sym in symbols:
        return sym

    candidates = [sym]
    if exchange.id == "krakenfutures":
        if ":" not in sym and "/" in sym:
            base, quote = sym.split("/", 1)
            candidates.append(f"{base}/{quote}:USD")
            candidates.append(f"{base}/{quote}:USDT")
        if "/" not in sym and ":" not in sym and len(sym) >= 6:
            candidates.append(f"{sym[:3]}/{sym[3:]}:USD")

    for c in candidates:
        if c in symbols:
            return c

    def best_guess():
        base = None
        if "/" in sym:
            base, quote = sym.split("/", 1)
        else:
            for b in ["BTC","ETH","SOL","XRP","ADA","LTC","DOGE","DOT","BNB"]:
                if sym.upper().startswith(b):
                    base = b
                    break
        for m in markets.values():
            u = m.get("symbol")
            if not u:
                continue
            m_base = m.get("base")
            m_settle = m.get("settle")
            if not m.get("contract"):
                continue
            if base and m_base and m_base.upper() != base.upper():
                continue
            if m_settle and m_settle.upper() not in ["USD","USDT"]:
                continue
            return u
        return None

    guess = best_guess()
    if guess:
        return guess
    return sym

# =====================
# Exchange Factory
# =====================
def make_exchange(exchange_id: str, paper: bool, api_key: str, api_secret: str):
    aliases = {
        "kraken_futures": "krakenfutures",
        "kraken-derivatives": "krakenfutures"
    }
    exchange_id = aliases.get(exchange_id, exchange_id)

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
            log.info("[Exchange] PAPER=true -> sandbox_mode enabled")
        except Exception as e:
            log.warning(f"[Exchange] sandbox_mode failed: {e}")
    return exchange

# =====================
# AI Imports (from provided modules)
# =====================
try:
    from evaluator import eval_metrics, daily_metrics
except Exception as e:
    def eval_metrics(trades: pd.DataFrame) -> dict:
        if trades is None or trades.empty:
            return dict(pnl=0.0, sharpe=0.0, max_dd=0.0, hit_rate=0.0, profit_factor=0.0)
        pnl_total = float(trades.get("pnl", pd.Series([0.0])).sum())
        ret = trades.get("pnl", pd.Series([0.0]))
        sharpe = float((ret.mean() / (ret.std() + 1e-9)) * (len(ret) ** 0.5))
        equity = trades.get("equity", pd.Series([0.0]))
        max_dd = float((equity.cummax() - equity).max()) if len(equity) else 0.0
        hit_rate = float((trades.get("pnl", pd.Series([0.0])) > 0).mean())
        gains = trades.loc[trades.get("pnl", pd.Series([])) > 0, "pnl"].sum() if "pnl" in trades else 0.0
        losses = trades.loc[trades.get("pnl", pd.Series([])) < 0, "pnl"].sum() if "pnl" in trades else 0.0
        profit_factor = float(gains / (abs(losses) + 1e-9)) if (abs(losses) + 1e-9) else 0.0
        return dict(pnl=pnl_total, sharpe=sharpe, max_dd=max_dd, hit_rate=hit_rate, profit_factor=profit_factor)

    def daily_metrics(trades: pd.DataFrame, strategy_id: str) -> pd.DataFrame:
        if trades is None or trades.empty:
            return pd.DataFrame(columns=["date","strategy_id","pnl","sharpe","max_dd","hit_rate","profit_factor"])
        trades = trades.copy()
        trades["date"] = pd.to_datetime(trades["time"]).dt.date
        groups = []
        for day, df in trades.groupby("date"):
            m = eval_metrics(df)
            m.update(date=str(day), strategy_id=strategy_id)
            groups.append(m)
        return pd.DataFrame(groups)

try:
    from ai_analyst import generate_proposals
except Exception:
    def generate_proposals(metrics: dict, params: dict) -> dict:
        p = dict(params)
        p["EMA_FAST"] = max(3, min(params.get("EMA_FAST", 5) + 1, 12))
        return {"proposals":[{"proposal":"Schnellerer Entry","param_diff":{"EMA_FAST":p["EMA_FAST"]},"params":p,"rationale":"Fallback Heuristik","expected_risk":"=","expected_return":"+"}]}

try:
    from shadow_canary import orchestrate_once
except Exception:
    def orchestrate_once():
        return False, "shadow_canary module missing"

# Profitability pack (regime, sizer, router, ensemble, cost monitor)
try:
    from regime_detector import RegimeConfig, detect_regime
except Exception:
    class RegimeConfig:
        def __init__(self, ema_fast=20, ema_slow=50, vol_threshold=0.015): 
            self.ema_fast=ema_fast; self.ema_slow=ema_slow; self.vol_threshold=vol_threshold
    def detect_regime(df, cfg): return "trend"

try:
    from strategy_router import RouterConfig, route
except Exception:
    class RouterConfig:
        def __init__(self, trend_strategy="ema_cross", meanrev_strategy="vwap_revert", no_trade_on_noise=True):
            self.trend_strategy=trend_strategy; self.meanrev_strategy=meanrev_strategy; self.no_trade_on_noise=no_trade_on_noise
    def route(regime, cfg): return cfg.trend_strategy if regime=="trend" else ("" if cfg.no_trade_on_noise else cfg.meanrev_strategy)

try:
    from position_sizer import PositionSizer
except Exception:
    class PositionSizer:
        def __init__(self, min_frac=0.1,max_frac=1.0,target_risk=0.0015,atr_mult=1.6):
            self.min_frac=min_frac; self.max_frac=max_frac; self.target_risk=target_risk; self.atr_mult=atr_mult
        def size_from_atr(self, equity_usd, price, atr, contract_value=1.0):
            if price<=0 or atr<=0 or equity_usd<=0: return 0.0
            risk_dollars=self.target_risk*equity_usd
            stop=self.atr_mult*atr
            qty=risk_dollars/max(stop,1e-9)
            frac=min(max(self.min_frac, qty*price/max(equity_usd,1e-9)), self.max_frac)
            return frac

try:
    from ensemble import parse_weights, combine_signals
except Exception:
    def parse_weights(spec):
        return {"ema_cross":1.0}
    def combine_signals(signals, weights):
        return 1 if signals.get("ema_cross",0)>0 else (-1 if signals.get("ema_cross",0)<0 else 0)

try:
    from cost_monitor import fee_burden_ratio, should_reduce_trading
except Exception:
    def fee_burden_ratio(trades: pd.DataFrame, window: int = 200):
        return 0.0
    def should_reduce_trading(fee_to_pnl: float, max_ratio: float = 0.25) -> bool:
        return False

# =====================
# Param Storage
# =====================
DEFAULT_PARAMS = {"EMA_FAST":5,"EMA_SLOW":18,"STOP_ATR_MULT":1.6,"TAKE_PROFIT_RR":2.0,"COOLDOWN_BARS":0}

def load_params():
    if STATE_PARAMS.exists():
        return json.loads(STATE_PARAMS.read_text(encoding="utf-8"))
    STATE_PARAMS.write_text(json.dumps(DEFAULT_PARAMS, indent=2), encoding="utf-8")
    return dict(DEFAULT_PARAMS)

def save_params(p):
    STATE_PARAMS.write_text(json.dumps(p, indent=2), encoding="utf-8")

PARAMS = load_params()

# =====================
# Trade Logging
# =====================
def log_trade(trade: dict, shadow: bool=False):
    path = TRADES_SHADOW_CSV if shadow else TRADES_CSV
    df = pd.DataFrame([trade])
    if path.exists():
        old = pd.read_csv(path)
        df = pd.concat([old, df], ignore_index=True)
    df.to_csv(path, index=False)

def end_of_bar_update_equity(equity_value: float, shadow: bool=False):
    row = dict(
        time=datetime.now(timezone.utc).isoformat(),
        symbol="",
        side="",
        qty=0.0,
        price=0.0,
        pnl=0.0,
        equity=float(equity_value)
    )
    log_trade(row, shadow=shadow)

# =====================
# TA helpers
# =====================
def ohlcv_to_df(ohlcv):
    # ohlcv: [timestamp, open, high, low, close, volume]
    cols = ["time","open","high","low","close","volume"]
    df = pd.DataFrame(ohlcv, columns=cols)
    df["time"] = pd.to_datetime(df["time"], unit="ms", utc=True).dt.tz_convert("UTC")
    return df

def ema(series: pd.Series, span: int):
    return series.ewm(span=span, adjust=False).mean()

def compute_atr(df: pd.DataFrame, period: int = 14) -> float:
    if len(df) < period + 2: 
        return 0.0
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    close = df["close"].astype(float)
    prev_close = close.shift(1)
    tr = pd.concat([(high - low), (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/period, adjust=False).mean()
    return float(atr.iloc[-1])

def vwap(df: pd.DataFrame, window: int = 50):
    pv = df["close"].astype(float) * df["volume"].astype(float)
    vol = df["volume"].astype(float).rolling(window).sum()
    pv_sum = pv.rolling(window).sum()
    out = pv_sum / (vol + 1e-9)
    return float(out.iloc[-1]) if len(out) else 0.0

# =====================
# Daily Learning
# =====================
def run_daily_learning():
    trades = pd.read_csv(TRADES_CSV) if TRADES_CSV.exists() else pd.DataFrame(columns=["time","equity","pnl"])
    metrics_today = daily_metrics(trades, strategy_id="baseline")
    if METRICS_CSV.exists():
        old = pd.read_csv(METRICS_CSV)
        not_today = old[~old["date"].isin(metrics_today["date"])]
        out = pd.concat([not_today, metrics_today], ignore_index=True)
    else:
        out = metrics_today
    out.to_csv(METRICS_CSV, index=False)

    last_rows = out.tail(7).to_dict(orient="records")
    metrics_for_ai = {
        "window": last_rows,
        "agg": {
            "pnl": float(out["pnl"].tail(7).sum()) if not out.empty else 0.0,
            "sharpe": float(out["sharpe"].tail(7).mean()) if not out.empty else 0.0,
            "max_dd": float(out["max_dd"].tail(7).max()) if not out.empty else 0.0,
            "profit_factor": float(out["profit_factor"].tail(7).mean()) if not out.empty else 0.0
        }
    }
    proposals = generate_proposals(metrics_for_ai, PARAMS)
    PROPOSALS_JSON.write_text(json.dumps(proposals, indent=2), encoding="utf-8")

    top = proposals.get("proposals", [])
    if top:
        best = top[0]
        shadow_params = dict(PARAMS)
        shadow_params.update(best.get("params", {}))
        log.info("[Shadow] Proposal prepared. Run your paper strategy with these params.")
    ok, reason = orchestrate_once()
    log.info(f"[Governor] Promotion={ok} reason={reason}")

# =====================
# MAIN LOOP (Ticker + Decision Demo)
# =====================
def run():
    env_path = os.getenv("ENV_PATH", ".env")
    load_dotenv(dotenv_path=env_path, override=False)
    log.add('logs/bot_ai_integrated.log', rotation='5 MB', retention=3, enqueue=True)

    PAPER = env_bool("PAPER", False)
    EXCHANGE = os.getenv("EXCHANGE", "krakenfutures")
    SYMBOLS = env_list("SYMBOLS", "BTC/USD:USD,ETH/USD:USD,SOL/USD:USD")
    TIMEFRAME = os.getenv("TIMEFRAME", "1m")
    OHLCV_LIMIT = env_int("OHLCV_LIMIT", 500)
    ALLOW_TRADING = env_bool("ALLOW_TRADING", True)

    API_KEY = (os.getenv("API_KEY") or os.getenv("KRAKEN_FUTURES_API_KEY") or "").strip()
    API_SECRET = (os.getenv("API_SECRET") or os.getenv("KRAKEN_FUTURES_API_SECRET") or "").strip()

    # Profitability pack settings
    REGIME_ENABLED = env_bool("REGIME_ENABLED", True)
    REGIME_TREND_EMA_FAST = env_int("REGIME_TREND_EMA_FAST", 20)
    REGIME_TREND_EMA_SLOW = env_int("REGIME_TREND_EMA_SLOW", 50)
    REGIME_VOL_THRESHOLD = env_float("REGIME_VOL_THRESHOLD", 0.015)

    ROUTER_ENABLED = env_bool("ROUTER_ENABLED", True)
    ROUTER_TREND_STRATEGY = os.getenv("ROUTER_TREND_STRATEGY", "ema_cross")
    ROUTER_MEANREV_STRATEGY = os.getenv("ROUTER_MEANREV_STRATEGY", "vwap_revert")
    ROUTER_NO_TRADE_ON_NOISE = env_bool("ROUTER_NO_TRADE_ON_NOISE", True)

    SIZER_ENABLED = env_bool("SIZER_ENABLED", True)
    SIZER_MIN_FRACTION = env_float("SIZER_MIN_FRACTION", 0.10)
    SIZER_MAX_FRACTION = env_float("SIZER_MAX_FRACTION", 1.00)
    SIZER_TARGET_RISK = env_float("SIZER_TARGET_RISK_PER_TRADE", 0.0015)
    SIZER_ATR_MULT = env_float("SIZER_ATR_MULT", 1.6)

    ENSEMBLE_ENABLED = env_bool("ENSEMBLE_ENABLED", True)
    ENSEMBLE_WEIGHTS = os.getenv("ENSEMBLE_WEIGHTS", "ema_cross:0.5,vwap_revert:0.3,breakout:0.2")

    COST_MONITOR_ENABLED = env_bool("COST_MONITOR_ENABLED", True)
    COST_MAX_FEE_TO_PNL = env_float("COST_MAX_FEE_TO_PNL", 0.25)

    MAX_NOTIONAL_USDT = env_float("MAX_NOTIONAL_USDT", 1.0)

    if ALLOW_TRADING and (not API_KEY or not API_SECRET):
        log.warning("ALLOW_TRADING=true aber keine API Keys gefunden – schalte auf DRY-RUN um.")
        ALLOW_TRADING = False

    exchange = make_exchange(EXCHANGE, PAPER, API_KEY, API_SECRET)

    try:
        markets = exchange.load_markets()
        log.info(f"Loaded {len(markets)} markets.")
    except Exception as e:
        log.error(f"Failed to load markets: {e}")

    # Daily learning at start if flag
    if env_bool("RUN_DAILY_LEARNING_ON_START", False):
        run_daily_learning()

    # Precompute weight map
    weight_map = parse_weights(ENSEMBLE_WEIGHTS) if ENSEMBLE_ENABLED else {}

    # Main loop
    while True:
        for s in SYMBOLS:
            try:
                norm = normalize_symbol_for_exchange(exchange, s)

                # --- Price + OHLCV fetch for decisions ---
                ticker = exchange.fetch_ticker(norm)
                last_price = ticker.get("last")
                ohlcv = []
                try:
                    ohlcv = exchange.fetch_ohlcv(norm, timeframe=TIMEFRAME, limit=min(OHLCV_LIMIT, 1000))
                except Exception as e:
                    log.warning(f"[{norm}] OHLCV error: {e}")
                df = ohlcv_to_df(ohlcv) if ohlcv else pd.DataFrame(columns=["time","open","high","low","close","volume"])

                # --- Signals (very simple baselines) ---
                ema_fast = ema(df["close"], span=max(3, PARAMS.get("EMA_FAST", 5))) if not df.empty else pd.Series(dtype=float)
                ema_slow = ema(df["close"], span=max(ema_fast.shape[0] and 9 or 9, PARAMS.get("EMA_SLOW", 18))) if not df.empty else pd.Series(dtype=float)
                ema_cross_signal = 0
                if len(ema_fast) > 2 and len(ema_slow) > 2:
                    ema_cross_signal = 1 if ema_fast.iloc[-1] > ema_slow.iloc[-1] else (-1 if ema_fast.iloc[-1] < ema_slow.iloc[-1] else 0)

                vwap_val = vwap(df, window=50) if not df.empty else 0.0
                vwap_revert_signal = 0
                if not df.empty:
                    c = float(df["close"].iloc[-1])
                    if c < vwap_val * 0.998: vwap_revert_signal = +1
                    elif c > vwap_val * 1.002: vwap_revert_signal = -1

                breakout_signal = 0
                if len(df) >= 80:
                    hh = float(df["high"].tail(80).max())
                    ll = float(df["low"].tail(80).min())
                    c = float(df["close"].iloc[-1])
                    if c > hh: breakout_signal = +1
                    elif c < ll: breakout_signal = -1

                # --- Regime detection ---
                regime = "trend"
                if REGIME_ENABLED:
                    cfg_reg = RegimeConfig(ema_fast=REGIME_TREND_EMA_FAST, ema_slow=REGIME_TREND_EMA_SLOW, vol_threshold=REGIME_VOL_THRESHOLD)
                    try:
                        regime = detect_regime(df[["time","close"]].copy(), cfg_reg)
                    except Exception as e:
                        log.warning(f"[{norm}] regime detect failed: {e}")

                # --- Router ---
                chosen_strategy = "ema_cross"
                if ROUTER_ENABLED:
                    cfg_r = RouterConfig(trend_strategy=ROUTER_TREND_STRATEGY, meanrev_strategy=ROUTER_MEANREV_STRATEGY, no_trade_on_noise=ROUTER_NO_TRADE_ON_NOISE)
                    chosen_strategy = route(regime, cfg_r)
                    if chosen_strategy == "":
                        log.info(f"[{norm}] Regime={regime} → flat (no-trade)")
                        continue

                # --- Ensemble combine ---
                final_dir = 0
                if ENSEMBLE_ENABLED:
                    signals = {"ema_cross": ema_cross_signal, "vwap_revert": vwap_revert_signal, "breakout": breakout_signal}
                    final_dir = combine_signals(signals, weight_map)
                else:
                    final_dir = ema_cross_signal

                # --- Cost monitor ---
                if COST_MONITOR_ENABLED:
                    try:
                        trades_df = pd.read_csv(TRADES_CSV) if TRADES_CSV.exists() else pd.DataFrame(columns=["pnl","fee"])
                        ratio = fee_burden_ratio(trades_df, window=200)
                        if should_reduce_trading(ratio, max_ratio=COST_MAX_FEE_TO_PNL):
                            log.info(f"[{norm}] Fees high ({ratio:.2f}) → reduce trading (flat).")
                            final_dir = 0
                    except Exception as e:
                        log.warning(f"[{norm}] cost monitor failed: {e}")

                # --- Position sizing ---
                fraction = SIZER_MIN_FRACTION
                if SIZER_ENABLED:
                    atr = compute_atr(df) if not df.empty else 0.0
                    sizer = PositionSizer(min_frac=SIZER_MIN_FRACTION, max_frac=SIZER_MAX_FRACTION, target_risk=SIZER_TARGET_RISK, atr_mult=SIZER_ATR_MULT)
                    fraction = sizer.size_from_atr(equity_usd=1_000.0, price=last_price or 0.0, atr=atr)  # replace equity_usd with your real equity
                notional_cap = MAX_NOTIONAL_USDT * max(0.0, min(1.0, fraction))

                # --- Decision logging (placeholder for real order execution) ---
                side = "long" if final_dir > 0 else ("short" if final_dir < 0 else "flat")
                log.info(f"[{norm}] regime={regime} strat={chosen_strategy} dir={side} size≈{notional_cap:.2f} last={last_price}")

                # Here you would place/cancel orders based on final_dir and notional_cap.
                # Keep ALLOW_TRADING guard true to actually trade.
                # ...

            except Exception as e:
                log.warning(f"[{s}] decision loop error: {e}")

        time.sleep(60)

if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        log.info("Stopped by user.")
