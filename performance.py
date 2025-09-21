class PerformanceTracker:
    def __init__(self):
        self.position = 0.0
        self.realized_pnl = 0.0
        self.unrealized_pnl = 0.0

    def summary(self, price: float):
        return {"position": self.position, "realized_pnl": self.realized_pnl, "unrealized_pnl": self.unrealized_pnl}
