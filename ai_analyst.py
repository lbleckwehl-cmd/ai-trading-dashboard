import json, os
from typing import Dict

PROMPT_STUB = """System: Du bist der Risk Coach eines Krypto Bots. Ziele: Ertrag mit strikter Drawdown Kontrolle.
Antworte operativ, kurz, JSON only mit Schlüsseln: proposal, param_diff, rationale, expected_risk, expected_return, safety_checks.

User: Hier sind Kennzahlen (JSON) und aktuelle Parameter (JSON). 
Erstelle maximal drei Vorschläge mit begründeten Parametern und Sicherheitsprüfungen.
"""

def rule_based_proposals(metrics: Dict, params: Dict):
    # Minimal, sichere Heuristik falls kein API Key vorhanden ist
    proposals = []
    # Proposal A: leicht schnellerer Entry
    p1 = dict(params)
    p1["EMA_FAST"] = max(3, min(params.get("EMA_FAST", 5) + 1, 12))
    p1["EMA_SLOW"] = max(9, params.get("EMA_SLOW", 18))
    proposals.append({
        "proposal": "Schnellerer Entry, gleicher Drawdown",
        "param_diff": {k: p1[k] for k in ["EMA_FAST","EMA_SLOW"]},
        "params": p1,
        "rationale": "Zu wenige Einstiege bei Seitwärtsphasen",
        "expected_risk": "unverändert",
        "expected_return": "+",
        "safety_checks": ["Caps bleiben unverändert", "Max Trades/h unverändert"]
    })
    # Proposal B: Overtrading dämpfen
    p2 = dict(params)
    p2["COOLDOWN_BARS"] = max(0, min(params.get("COOLDOWN_BARS", 0) + 1, 5))
    proposals.append({
        "proposal": "Cooldown erhöhen zur Reduktion von Overtrading",
        "param_diff": {"COOLDOWN_BARS": p2["COOLDOWN_BARS"]},
        "params": p2,
        "rationale": "Viele kleine Verlusttrades an trendlosen Tagen",
        "expected_risk": "-",
        "expected_return": "+/-",
        "safety_checks": ["Caps bleiben unverändert"]
    })
    # Proposal C: Stop feinjustieren
    p3 = dict(params)
    p3["STOP_ATR_MULT"] = max(1.0, min(params.get("STOP_ATR_MULT", 1.6) + 0.2, 3.5))
    proposals.append({
        "proposal": "Stop leicht weiter, um Whipsaws zu reduzieren",
        "param_diff": {"STOP_ATR_MULT": p3["STOP_ATR_MULT"]},
        "params": p3,
        "rationale": "Viele knappe Stopouts kurz vor Trendfortsetzung",
        "expected_risk": "+/-",
        "expected_return": "+",
        "safety_checks": ["Caps bleiben unverändert"]
    })
    return proposals

def generate_proposals(metrics: Dict, params: Dict) -> Dict:
    # Placeholder: try provider, else fallback
    # You can wire your OpenAI call here using PROMPT_STUB
    return {"proposals": rule_based_proposals(metrics, params)}
