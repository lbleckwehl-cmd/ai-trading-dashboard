import json
from datetime import datetime, timezone
from pathlib import Path

class TradeLogger:
    def __init__(self, root_dir="."):
        self.log_dir = Path(root_dir) / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.file = self.log_dir / "trades.jsonl"

    def log(self, **kwargs):
        row = {"ts_iso": datetime.now(timezone.utc).isoformat()}
        row.update(kwargs)
        self.file.open("a", encoding="utf-8").write(json.dumps(row, ensure_ascii=False) + "\n")
