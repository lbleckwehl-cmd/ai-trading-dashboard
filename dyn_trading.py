from collections import namedtuple
Levels = namedtuple("Levels", "stop take_profit")

def compute_levels(signal, price, atr, atr_mult, tp_r_mult):
    if atr is None:
        atr = price * 0.002  # fallback 0.2%
    stop_dist = atr * atr_mult
    tp_dist = stop_dist * tp_r_mult
    if signal == "long":
        return Levels(stop=price - stop_dist, take_profit=price + tp_dist)
    else:
        return Levels(stop=price + stop_dist, take_profit=price - tp_dist)
