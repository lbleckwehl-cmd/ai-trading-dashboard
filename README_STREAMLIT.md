# Streamlit Dashboard — AI Trading Bot

## Schnell deployen (Streamlit Cloud)
1. Neues **GitHub Repo** erstellen und diese Dateien committen
2. Auf https://streamlit.io -> "Deploy an app" -> Repository auswählen
3. **Main file path**: `streamlit_app.py`
4. Python-Version: 3.11 (oder 3.10)
5. Requirements: `requirements.txt`
6. Deploy klicken -> fertige URL wie `https://dein-bot.streamlit.app`

## Daten füttern
Das Dashboard liest Dateien aus dem Ordner `data/`:
- `markets.json` → {"exchange":"krakenfutures","symbols":["BTC/USD:USD", ...]}
- `ohlcv/<symbol>_<tf>.csv` → Spalten: `time,open,high,low,close,volume`
  - Beispiel-Datei: `data/ohlcv/BTC_USD_USD_1m.csv`
- `trades.csv` → Spalten: `time,symbol,side,qty,price,pnl,equity,fee`
- `positions.json` → Liste oder {"positions":[...]}
- `ai_summary.txt` → Freitext
- Logs optional: `logs/bot.log` (nur lesend)

### Einfachste Variante (empfohlen)
- Lass deinen Bot nach jedem Lauf die Dateien in **das GitHub Repo** (Ordner `data/`) committen und pushen.
- Streamlit Cloud lädt die Daten beim Seitenaufruf neu (kein Restart nötig).

**PowerShell Beispiel (im Bot-Verzeichnis):**
```powershell
git pull
git add data\* logs\bot.log
git commit -m "update dashboard data"
git push
```

**Python Beispiel (automatisch, mit GitHub PAT in env `GIT_TOKEN`):**
- gerne nachreichen, wenn gewünscht; ich generiere dir ein Skript.

## Lokal testen
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
# öffnet: http://localhost:8501
```
