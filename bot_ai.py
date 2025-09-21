import os, time, json, csv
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
    from evaluator import eval_metrics, daily_metrics  # provided in dashboard package
except Exception as e:
    # minimal inline fallback
    def eval_metrics(trades: pd.DataFrame) -> dict:
        if trades is None or trades.empty:
            return dict(pnl=0.0, sharpe=0.0, max_dd=0.0, hit_rate=0.0, profit_factor=0.0)
        pnl_total = float(trades["pnl"].sum()) if "pnl" in trades else 0.0
        ret = trades["pnl"] if "pnl" in trades else pd.Series([0.0])
        sharpe = float((ret.mean() / (ret.std() + 1e-9)) * (len(ret) ** 0.5))
        equity = trades["equity"] if "equity" in trades else pd.Series([0.0])
        max_dd = float((equity.cummax() - equity).max()) if len(equity) else 0.0
        hit_rate = float((trades["pnl"] > 0).mean()) if "pnl" in trades else 0.0
        gains = trades.loc[trades.get("pnl", pd.Series([])) > 0, "pnl"].sum() if "pnl" in trades else 0.0
        losses = trades.loc[trades.get("pnl", pd.Series([])) < 0, "pnl"].sum() if "pnl" in trades else 0.0
        profit_factor = float(gains / (abs(losses) + 1e-9))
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
    # minimalist fallback proposals
    def generate_proposals(metrics: dict, params: dict) -> dict:
        p = dict(params)
        p["EMA_FAST"] = max(3, min(params.get("EMA_FAST", 5) + 1, 12))
        return {"proposals":[{"proposal":"Schnellerer Entry","param_diff":{"EMA_FAST":p["EMA_FAST"]},"params":p,"rationale":"Fallback Heuristik","expected_risk":"=","expected_return":"+"}]}

# Shadow/Canary orchestrator
try:
    from shadow_canary import orchestrate_once
except Exception:
    def orchestrate_once():
        return False, "shadow_canary module missing"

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
# Daily Learning
# =====================
def run_daily_learning():
    # Update metrics
    trades = pd.read_csv(TRADES_CSV) if TRADES_CSV.exists() else pd.DataFrame(columns=["time","equity","pnl"])
    metrics_today = daily_metrics(trades, strategy_id="baseline")
    if METRICS_CSV.exists():
        old = pd.read_csv(METRICS_CSV)
        not_today = old[~old["date"].isin(metrics_today["date"])]
        out = pd.concat([not_today, metrics_today], ignore_index=True)
    else:
        out = metrics_today
    out.to_csv(METRICS_CSV, index=False)

    # Proposals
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

    # Shadow run trigger (only parameters; actual execution is user-defined)
    top = proposals.get("proposals", [])
    if top:
        best = top[0]
        shadow_params = dict(PARAMS)
        shadow_params.update(best.get("params", {}))
        # Here you would run your paper strategy with shadow_params, same feed:
        # run_strategy(mode="paper", params=shadow_params, strategy_id="shadow_auto")
        log.info("[Shadow] Proposal prepared. Please run your paper strategy with the suggested params.")
    else:
        log.info("[AI] No proposals generated.")

    ok, reason = orchestrate_once()
    log.info(f"[Governor] Promotion={ok} reason={reason}")

# =====================
# MAIN LOOP (Ticker Demo + optional daily trigger)
# =====================
def run():
    env_path = os.getenv("ENV_PATH", ".env")
    load_dotenv(dotenv_path=env_path, override=False)
    log.add('logs/bot_ai.log', rotation='5 MB', retention=3, enqueue=True)

    PAPER = env_bool("PAPER", False)
    EXCHANGE = os.getenv("EXCHANGE", "krakenfutures")
    SYMBOLS = env_list("SYMBOLS", "BTC/USD:USD,ETH/USD:USD,SOL/USD:USD")
    ALLOW_TRADING = env_bool("ALLOW_TRADING", True)

    API_KEY = (os.getenv("API_KEY") or os.getenv("KRAKEN_FUTURES_API_KEY") or "").strip()
    API_SECRET = (os.getenv("API_SECRET") or os.getenv("KRAKEN_FUTURES_API_SECRET") or "").strip()

    if ALLOW_TRADING and (not API_KEY or not API_SECRET):
        log.warning("ALLOW_TRADING=true aber keine API Keys gefunden – schalte auf DRY-RUN um.")
        ALLOW_TRADING = False

    exchange = make_exchange(EXCHANGE, PAPER, API_KEY, API_SECRET)

    try:
        markets = exchange.load_markets()
        log.info(f"Loaded {len(markets)} markets.")
    except Exception as e:
        log.error(f"Failed to load markets: {e}")

    # Optional: einmal pro Start Daily Learning auslösen wenn FLAG gesetzt
    if env_bool("RUN_DAILY_LEARNING_ON_START", False):
        run_daily_learning()

    # Ticker Loop (Demo)
    while True:
        for s in SYMBOLS:
            try:
                norm = normalize_symbol_for_exchange(exchange, s)
                ticker = exchange.fetch_ticker(norm)
                price = ticker.get("last")
                log.info(f"[{norm}] last={price}")
            except Exception as e:
                log.warning(f"[{s}] ticker error: {e}")
        time.sleep(60)

if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        log.info("Stopped by user.")
