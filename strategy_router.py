from dataclasses import dataclass

@dataclass
class RouterConfig:
    trend_strategy: str = "ema_cross"
    meanrev_strategy: str = "vwap_revert"
    no_trade_on_noise: bool = True

def route(regime: str, cfg: RouterConfig) -> str:
    if regime == "trend":
        return cfg.trend_strategy
    if regime == "meanrev":
        return cfg.meanrev_strategy
    # noise regime
    return "" if cfg.no_trade_on_noise else cfg.meanrev_strategy
