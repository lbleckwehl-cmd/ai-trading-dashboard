from __future__ import annotations
import os, time
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

try:
    from openai import OpenAI
except Exception:
    OpenAI = None  # handled below

@dataclass
class AISummaryConfig:
    enabled: bool = False
    api_key: str = ""
    base_url: Optional[str] = None
    model: str = "gpt-4o-mini"
    max_tokens: int = 400
    min_interval_sec: int = 15 * 60  # 15 minutes

class AISummarizer:
    def __init__(self, cfg: AISummaryConfig):
        self.cfg = cfg
        self._client = None
        self._last_ts = 0.0
        if self.cfg.enabled and self.cfg.api_key and OpenAI is not None:
            kwargs = {}
            if self.cfg.base_url:
                kwargs["base_url"] = self.cfg.base_url
            self._client = OpenAI(api_key=self.cfg.api_key, **kwargs)

    def can_run(self) -> bool:
        if not self.cfg.enabled or self._client is None:
            return False
        now = time.time()
        if now - self._last_ts < self.cfg.min_interval_sec:
            return False
        self._last_ts = now
        return True

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(Exception),
    )
    def summarize(self, context: Dict[str, Any]) -> Optional[str]:
        if not self.can_run():
            return None
        messages = [
            {"role": "system", "content": (
                "You are a concise trading assistant. "
                "Summarize market context and the bot's recent actions in 6 bullets max. "
                "Avoid financial advice. Keep it factual and short."
            )},
            {"role": "user", "content": (
                "Context JSON:\n"
                + str(context)
            )},
        ]
        try:
            resp = self._client.chat.completions.create(
                model=self.cfg.model,
                messages=messages,
                temperature=0.2,
                max_tokens=self.cfg.max_tokens,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            return f"(AI summary failed: {e})"
