import os
import json
import re
import requests
from datetime import datetime

class AIAdvisor:
    """
    Pulls simple macro (fear&greed) and asks OpenAI for parameter recommendations.
    Expects OPENAI_API_KEY in .env and CONFIG["OPENAI_MODEL"].
    """
    def __init__(self, model="gpt-5"):
        self.model = model
        self.api_key = os.getenv("OPENAI_API_KEY", "")

    def _fetch_fear_greed(self):
        try:
            r = requests.get("https://api.alternative.me/fng/")
            j = r.json()
            return {
                "value": j["data"][0]["value"],
                "value_classification": j["data"][0]["value_classification"],
                "timestamp": j["data"][0]["timestamp"],
            }
        except Exception:
            return {}

    def build_prompt(self, telemetry: dict):
        macro = {"fear_greed": self._fetch_fear_greed()}
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "telemetry": telemetry,
            "macro": macro,
        }
        instructions = (
            "Analysiere die folgenden Trading-Daten und Makrodaten und gib "
            "prägnante, sichere Parameter-Vorschläge im JSON-Format zurück. "
            "Ändere nur diese Schlüssel (falls sinnvoll): "
            "EMA_FAST, EMA_SLOW, MAX_NOTIONAL_USDT, MAX_TRADES_PER_HOUR, SYMBOL_PRIORITY. "
            "Wähle konservative Anpassungen. Antworte NUR mit JSON."
        )
        return instructions + "\n\n" + json.dumps(payload, indent=2)

    def _extract_json(self, text: str):
        # Try to extract first JSON object from text
        try:
            return json.loads(text)
        except Exception:
            pass
        m = re.search(r"\{.*\}", text, flags=re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
        return None

    def advise(self, telemetry: dict):
        if not self.api_key:
            return None  # no key configured -> skip
        prompt = self.build_prompt(telemetry)
        # OpenAI Chat Completions API v1 format
        try:
            import requests
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            body = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": "Du bist ein quantitativer Krypto-Handelsberater."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            }
            resp = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            parsed = self._extract_json(text)
            return parsed
        except Exception:
            return None
