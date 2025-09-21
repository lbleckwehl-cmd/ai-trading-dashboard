# AI Bot Dashboard — Online Deploy

## Optionen
- **Render** (einfach, gratis tier): 
  1. Repo/Ordner zu Git pushen
  2. Auf render.com "New +" → "Web Service" → dein Repo
  3. Render erkennt `render.yaml`
  4. Nach Deploy: URL öffnen, z. B. https://ai-bot-dashboard.onrender.com

- **Railway**:
  1. Repo verbinden
  2. Railway nutzt `railway.json` und startet `gunicorn`

- **Fly.io**:
  1. `fly launch` im Ordner
  2. `fly deploy`

- **Docker** (eigener Server):
  ```bash
  docker build -t ai-dashboard .
  docker run -p 8000:8000 -e DASH_UPLOAD_TOKEN=dein_token ai-dashboard
  ```

## Daten aktualisieren
Per Upload-API (empfohlen, wenn der Bot nicht auf dem gleichen Host läuft):
- Header: `X-Auth-Token: <DASH_UPLOAD_TOKEN>`
- Endpunkte (POST, Content = Dateiinhalt):
  - `/api/upload/metrics_daily.csv`
  - `/api/upload/trades.csv`
  - `/api/upload/proposals.json`
  - `/api/upload/audits.json`
  - `/api/upload/trades_shadow.csv` oder `/api/upload/trades_shadow_YYYYMMDD.csv`

Beispiel (PowerShell):
```powershell
$Headers = @{ "X-Auth-Token" = $env:DASH_UPLOAD_TOKEN }
Invoke-RestMethod -Uri "https://DEINE-URL/api/upload/metrics_daily.csv" -Method Post -Headers $Headers -InFile ".\data\metrics_daily.csv" -ContentType "text/csv"
```

## Lokale Struktur
```
/dashboard
  app.py
  /static
    index.html
    style.css
/data
  metrics_daily.csv
  trades.csv
  proposals.json
  audits.json
  trades_shadow_*.csv (optional)
```

## Sicherheit
- Setze `DASH_UPLOAD_TOKEN` als geheimes Env Var im Hosting
- Ohne gültigen Token sind Uploads blockiert
- Das Dashboard ist read-only außer den Upload-APIs
