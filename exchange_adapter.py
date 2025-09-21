import ccxt
import os, time

class ExchangeAdapter:
    def __init__(self, CONFIG):
        self.id = CONFIG["EXCHANGE"]
        if self.id != "kraken_futures":
            raise RuntimeError("Only kraken_futures supported in this package")
        self.client = ccxt.krakenfutures({
            "apiKey": os.getenv("KRAKEN_FUTURES_API_KEY"),
            "secret": os.getenv("KRAKEN_FUTURES_API_SECRET"),
            "enableRateLimit": True,
            "options": {"defaultType": "future"},
        })
        self.client.load_markets()

    def resolve_symbols(self, whitelist):
        # Map spot-like names to Kraken Futures PF_ symbols by ccxt unified symbols
        # ccxt uses 'BTC/USD:USD' for perp. We convert BTC/USD -> BTC/USD:USD
        out = []
        for s in whitelist:
            s = s.strip()
            if s.endswith(":USD"):
                out.append(s)
            else:
                out.append(f"{s}:USD")
        # verify existence
        markets = self.client.markets
        out2 = [s for s in out if s in markets]
        return out2

    def fetch_ticker(self, symbol):
        return self.client.fetch_ticker(symbol)

    def fetch_ohlcv(self, symbol, timeframe="1m", limit=200):
        return self.client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)

    def create_market_order(self, symbol, side, amount, params=None):
        params = params or {}
        typ = "market"
        return self.client.create_order(symbol, typ, side, amount, None, params)
