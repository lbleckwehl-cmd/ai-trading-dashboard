# Offline Dashboard Combo

Dieses Paket enthält:
- `dashboard_server.py` → Python-Server, der das Dashboard lokal auf http://localhost:8080 ausliefert
- `dashboard_offline_full.html` → das 100% Offline-Dashboard

## Start (Variante 1 - Direkt)
- Doppelklicke auf `dashboard_offline_full.html` und wähle deinen `data`-Ordner

## Start (Variante 2 - Offline Server)
1. Konsole öffnen und in den Ordner wechseln
   cd C:\Bot\Kraken
2. Server starten
   python dashboard_server.py --port 8080 --file dashboard_offline_full.html
3. Browser öffnet automatisch: http://localhost:8080/dashboard_offline_full.html
