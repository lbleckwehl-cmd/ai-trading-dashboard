from typing import Tuple, Dict

def pass_gates(new: Dict, old: Dict) -> Tuple[bool, str]:
    if new.get("sharpe", 0) < old.get("sharpe", 0) + 0.15:
        return False, "sharpe"
    if new.get("max_dd", 1) > old.get("max_dd", 1) * 1.10:
        return False, "drawdown"
    if new.get("profit_factor", 0) < max(1.2, old.get("profit_factor", 0)):
        return False, "profit_factor"
    return True, "ok"
