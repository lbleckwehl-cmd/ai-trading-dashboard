# PowerShell in-place patch for C:\Bot\Kraken\bot.py
$path = "C:\Bot\Kraken\bot.py"
$content = Get-Content $path -Raw

$pattern = "(?s)# 3\) Margin-Check.*?if not risk\.can_trade\(notional\)"
$replacement = @"
# 3) Margin-Check
notional = qty * price
if avail is not None:
    need = _required_margin(notional, CONFIG["MAX_LEVERAGE"])
    avail_str = f"{avail:.2f}"
    log.info(f"{symbol} qty={qty} (min={qty_min}) notional={notional:.2f} need≈{need:.2f} avail={avail_str}")
    if avail < need:
        log.error(f"{symbol} skip: not enough margin {avail_str} < {need:.2f}")
        continue
else:
    need = _required_margin(notional, CONFIG["MAX_LEVERAGE"])
    log.info(f"{symbol} qty={qty} (min={qty_min}) notional={notional:.2f} need≈{need:.2f} avail=unknown")
"@

# Since this is Python code, we can't trivially do a robust regex replace across newlines in PS without careful escaping.
# Guidance: open bot.py and manually replace the margin-check block with the text above,
# or re-extract the fixed bot.py from the provided zip.
