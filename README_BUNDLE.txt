Kraken Bot Bundle — Built-in Auto-Tuner
======================================
Inhalt
- bot.py                → Bot mit integriertem stündlichen Auto-Tuner & Hot-Reload
- auto_tuner.py         → OpenAI-gestütztes Tuning (schreibt params_override.json)
- session_analytics.py  → schreibt logs/hourly_summary.csv (für den Tuner)

Installation
-----------
1) ZIP entpacken nach C:\Bot\Kraken
2) .env prüfen:
   OPENAI_API_KEY=sk-...
   OPENAI_MODEL=gpt-5            (optional)
   # Gebühren & Edge
   TAKER_FEE_BPS=0.0005
   MAKER_FEE_BPS=0.0002
   FEE_EDGE_MULT=2.0
   MIN_EDGE_USD=0.05
   RANGE_EDGE_MULT=1.5
   # Spread & Routing
   MAX_SPREAD_BPS=0.0010
   ORDER_ROUTING=maker_first
   MAKER_PEG_BPS=0.0002
   MAKER_WAIT_SECONDS=2
   # Trading Windows (lokale Zeit)
   TRADING_WINDOWS=13:00-17:30,18:30-21:00

Start
-----
python C:\Bot\Kraken\bot.py

Was passiert automatisch?
- Alle 15 Minuten: `session_analytics.write_hourly_summary()` → `logs/hourly_summary.csv`
- Alle 60 Minuten: `auto_tuner.run_once()` → `params_override.json`
- Alle 15 Minuten: Bot lädt `params_override.json` (Hot-Reload) ohne Neustart

Hinweis
------
- Abhängigkeiten wie zuvor (ccxt, dotenv, requests, etc.).
- Logs: `logs/ai_tuner.jsonl`, `logs/hourly_summary.csv`, `logs/trades.jsonl`
