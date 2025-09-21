class EMAStrategy:
    def __init__(self, fast=3, slow=9):
        self.fast = fast
        self.slow = slow
        self._prices = []
        self._ema_fast = None
        self._ema_slow = None

    @staticmethod
    def on_price(self, price):
        self._prices.append(price)
        alpha_f = 2/(self.fast+1)
        alpha_s = 2/(self.slow+1)
        self._ema_fast = price if self._ema_fast is None else (alpha_f*price + (1-alpha_f)*self._ema_fast)
        self._ema_slow = price if self._ema_slow is None else (alpha_s*price + (1-alpha_s)*self._ema_slow)
        if len(self._prices) < self.slow+2:
            return None
        if self._ema_fast > self._ema_slow: return "long"
        if self._ema_fast < self._ema_slow: return "short"
        return None
