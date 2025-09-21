import logging, time, os
from pathlib import Path

def setup_logging(level_str="INFO"):
    level = getattr(logging, level_str.upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(asctime)s | %(levelname)s | %(message)s")
    return logging.getLogger("bot")

def sleep_secs(s):
    try:
        time.sleep(float(s))
    except:
        time.sleep(1.0)
