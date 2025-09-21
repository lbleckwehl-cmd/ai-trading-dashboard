import math

def get_contract_size(market: dict) -> float:
    try:
        return float(market.get("contractSize") or 1.0)
    except Exception:
        return 1.0

def get_min_amount(market: dict) -> int:
    limits = market.get("limits", {}) or {}
    amount = (limits.get("amount", {}) or {}).get("min", 1)
    try:
        amt = int(amount)
    except Exception:
        try:
            amt = int(math.ceil(float(amount)))
        except Exception:
            amt = 1
    return max(1, amt)

def clamp_amount(amount: int, market: dict) -> int:
    amt = int(max(1, amount))
    min_amt = get_min_amount(market)
    if amt < min_amt:
        amt = min_amt
    return amt

def to_contracts_from_notional(target_notional_usd: float, contract_size_usd: float) -> int:
    contract_size_usd = max(1e-12, float(contract_size_usd))
    return max(1, int(math.ceil(target_notional_usd / contract_size_usd)))

def min_order_notional_usd(market: dict) -> float:
    """
    Computes the minimal notional (USD) for a market: min_amount * contract_size.
    """
    cs = get_contract_size(market)
    mn = get_min_amount(market)
    return float(mn) * float(cs)
