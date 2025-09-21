# Apply this patch to bot.py (the one from kraken_v3_patch_base_qty)
# Replace the block starting at the comment `# 3) Margin-Check` with the block below.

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
