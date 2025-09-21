import math

class PositionSizer:
    def __init__(self, min_frac=0.1, max_frac=1.0, target_risk=0.0015, atr_mult=1.6):
        self.min_frac = float(min_frac)
        self.max_frac = float(max_frac)
        self.target_risk = float(target_risk)
        self.atr_mult = float(atr_mult)

    def size_from_atr(self, equity_usd: float, price: float, atr: float, contract_value=1.0):
        """
        Basic risk-based position sizing.
        Risk per trade = target_risk * equity.
        Stop distance = atr_mult * atr.
        For linear USD contracts, qty ≈ risk_dollars / (stop_distance).
        """
        if price <= 0 or atr <= 0 or equity_usd <= 0:
            return 0.0
        risk_dollars = self.target_risk * equity_usd
        stop_distance = self.atr_mult * atr
        if stop_distance <= 0:
            return 0.0
        qty = risk_dollars / stop_distance
        # translate to contract size if needed
        notional_fraction = min(max(self.min_frac, qty * price / max(equity_usd, 1e-9)), self.max_frac)
        return notional_fraction
