def min_qty_for_symbol(symbol, market):
    # simple per-symbol minimums
    if symbol.startswith("BTC/"): return 0.001
    if symbol.startswith("ETH/"): return 0.01
    if symbol.startswith("SOL/"): return 0.1
    return 1.0
