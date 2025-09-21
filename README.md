# AI Self-Improving Trading Bot — Dashboard Edition

## Inhalte
- `.env.example` konservative Live-Defaults
- `evaluator.py` Kennzahlen-Berechnung
- `ai_analyst.py` KI-Vorschlagslogik (fallback regelbasiert + Prompt Stub)
- `governor.py` Promotion Gates
- `shadow_canary.py` Orchestrator Skeleton
- `dashboard/` Flask App mit `index.html` + Chart.js
- `data/` Beispiel-Daten (CSV/JSON)

## Quickstart
1. Python 3.10+ installieren
2. `pip install -r requirements.txt`
3. `cd dashboard && python app.py`
4. Browser öffnen: http://localhost:8008

Eigene Daten:
- Schreibe deine Live-/Backtest-Daten nach `data/trades.csv` und `data/metrics_daily.csv`
- KI Vorschläge als `data/proposals.json` (oder über `ai_analyst.py` erzeugen)
- Der Orchestrator schreibt Audits in `data/audits.json`

## Einbindung in deinen Bot
- Nach jedem Handelstag: 
  - Trades/Equity persistieren
  - `evaluator.py` anwenden und `metrics_daily.csv` aktualisieren
  - `ai_analyst.generate_proposals()` aufrufen, Ergebnis in `data/proposals.json` schreiben
  - Shadow-Strategie mit Top Vorschlag laufen lassen und `shadow_canary.py` ausführen
  - Dashboard zeigt KPIs, Vorschläge und Audit-Entscheidungen

## Sicherheit
- Caps (`MAX_NOTIONAL_USDT`, `MAX_LEVERAGE`, etc.) werden **nie** durch KI geändert
- Canary Rollout immer nur mit `CANARY_FRACTION`
- Automatischer Rollback, wenn Gates verfehlt werden
