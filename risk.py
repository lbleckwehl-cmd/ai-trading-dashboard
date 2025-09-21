import time

class RiskGuard:
    def __init__(self, max_notional_usdt: float, max_trades_per_hour: int):
        self.base_cap = float(max_notional_usdt)
        self.max_tph = int(max_trades_per_hour)
        self.history = []  # [(ts, symbol)]
        self.disabled = set()

    def can_trade(self, symbol, notional, effective_min_cap):
        now = time.time()
        self.history = [t for t in self.history if now - t[0] < 3600]
        if len(self.history) >= self.max_tph:
            return False
        cap = max(self.base_cap, effective_min_cap)
        if notional > cap:
            return False
        self.history.append((now, symbol))
        return True

    def disable_symbol(self, symbol):
        self.disabled.add(symbol)

    def is_disabled(self, symbol):
        return symbol in self.disabled
