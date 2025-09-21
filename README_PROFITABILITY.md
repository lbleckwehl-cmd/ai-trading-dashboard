# Profitability Upgrade Pack + Offline Dashboard Server

## Inhalte
- `dashboard_server.py` → startet einen lokalen HTTP-Server und öffnet dein Offline-Dashboard automatisch
- `.env.additions.example` → zusätzliche Flags/Parameter für Regime, Sizer, Router, Ensemble, Cost-Monitor
- `regime_detector.py` → erkennt Marktregime (trend/meanrev/noise)
- `position_sizer.py` → ATR-basiertes, risikogesteuertes Positionssizing
- `strategy_router.py` → leitet abhängig vom Regime zu einer Strategie
- `ensemble.py` → kombiniert mehrere Signals zu einer Entscheidung
- `cost_monitor.py` → überwacht das Verhältnis Fees/PNL und drosselt bei Bedarf
- `INTEGRATION_SNIPPET.py` → Beispiel, wie du das in deinen Bot einhängst

## Offline Dashboard Server starten
1. Lege `dashboard_server.py` und `dashboard_offline_full.html` (aus dem anderen ZIP) in deinen Bot-Ordner (z. B. `C:\Bot\Kraken\`)
2. Starten:
   ```powershell
   cd C:\Bot\Kraken
   python dashboard_server.py --port 8080 --file dashboard_offline_full.html
   ```
3. Browser öffnet `http://localhost:8080/dashboard_offline_full.html`

## Einbau in deinen Bot
- Lies `.env.additions.example` und übertrage relevante Variablen in deine `.env`
- Binde je nach Bedarf die Module ein:
  - Regime bestimmen → `regime_detector.detect_regime(...)`
  - Strategie wählen → `strategy_router.route(...)`
  - Positionsgröße → `position_sizer.PositionSizer(...).size_from_atr(...)`
  - Ensemble → `ensemble.combine_signals(...)`
  - Kostenwächter → `cost_monitor.should_reduce_trading(...)`

## Empfehlung
- Beginne mit **Regime + Router** (No-Trade bei Noise) und **Sizer** (mehr Größe, wenn das Risiko vertretbar ist).
- Danach **Ensemble** aktivieren, um Signale zu glätten.
- **Cost Monitor** verhindert, dass Fees stille PnL-Killer werden.
