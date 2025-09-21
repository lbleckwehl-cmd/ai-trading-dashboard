# === Example usage inside your trading loop ===
# (1) Regime detection to choose strategy
from regime_detector import RegimeConfig, detect_regime
from strategy_router import RouterConfig, route
from position_sizer import PositionSizer
from ensemble import parse_weights, combine_signals
from cost_monitor import fee_burden_ratio, should_reduce_trading

# inputs: df with columns time, close (1m timeframe), recent atr value, equity, trades df with 'fee' and 'pnl'
cfg_reg = RegimeConfig(ema_fast=int(os.getenv("REGIME_TREND_EMA_FAST", "20")),
                       ema_slow=int(os.getenv("REGIME_TREND_EMA_SLOW", "50")),
                       vol_threshold=float(os.getenv("REGIME_VOL_THRESHOLD", "0.015")))
regime = detect_regime(df_prices, cfg_reg)  # 'trend' | 'meanrev' | 'noise'

cfg_r = RouterConfig(trend_strategy=os.getenv("ROUTER_TREND_STRATEGY","ema_cross"),
                     meanrev_strategy=os.getenv("ROUTER_MEANREV_STRATEGY","vwap_revert"),
                     no_trade_on_noise=os.getenv("ROUTER_NO_TRADE_ON_NOISE","true").lower() in ("1","true","yes"))
strategy_name = route(regime, cfg_r)
if strategy_name == "":
    # stay flat in noisy regime
    pass

# (2) Ensemble signals
weights = parse_weights(os.getenv("ENSEMBLE_WEIGHTS", "ema_cross:0.5,vwap_revert:0.3,breakout:0.2"))
signals = {
    "ema_cross": ema_cross_signal,   # your +1/0/-1 signal
    "vwap_revert": vwap_revert_signal,
    "breakout": breakout_signal
}
final_dir = combine_signals(signals, weights)  # +1, 0, -1

# (3) Adaptive position sizing by ATR risk
sizer = PositionSizer(min_frac=float(os.getenv("SIZER_MIN_FRACTION","0.10")),
                      max_frac=float(os.getenv("SIZER_MAX_FRACTION","1.00")),
                      target_risk=float(os.getenv("SIZER_TARGET_RISK_PER_TRADE","0.0015")),
                      atr_mult=float(os.getenv("SIZER_ATR_MULT","1.6")))
fraction = sizer.size_from_atr(equity_usd=current_equity, price=last_price, atr=current_atr)
# Apply cap: notional = MAX_NOTIONAL_USDT * fraction

# (4) Cost monitor to avoid fee drag
ratio = fee_burden_ratio(trades_df, window=200)
if should_reduce_trading(ratio, max_ratio=float(os.getenv("COST_MAX_FEE_TO_PNL","0.25"))):
    # reduce frequency or switch strategy to fewer trades (e.g., trend only)
    pass
