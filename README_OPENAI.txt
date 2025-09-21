OpenAI API Check Add-on
=======================

Dieses Add-on prüft, ob deine OpenAI API-Konfiguration funktioniert.

Dateien
- check_openai.py   → Sendet eine Mini-Chat-Completion ("Say OK.") an das Modell aus .env (OPENAI_MODEL, default gpt-5).

Voraussetzungen
- In deiner .env müssen folgende Variablen gesetzt sein:
  OPENAI_API_KEY=sk-...
  OPENAI_MODEL=gpt-5        (optional; Standard ist gpt-5)

Installation (Windows PowerShell)
1) ZIP entpacken nach C:\Bot\Kraken
   Expand-Archive -Path C:\Users\Admin\Downloads\openai_check_addon.zip -DestinationPath C:\Bot\Kraken -Force

2) .env prüfen/ergänzen
   notepad C:\Bot\Kraken\.env
   (falls OPENAI_API_KEY noch fehlt, hier eintragen)

3) Test ausführen
   python C:\Bot\Kraken\check_openai.py

Erwartete Ausgabe
- SUCCESS: OpenAI API antwortet in X.XXs; Model=gpt-5; Msg='OK'

Fehlerhinweise
- HTTP 401 → API Key falsch oder fehlt
- HTTP 404 → Modellname falsch (OPENAI_MODEL)
- HTTP 429 → Rate limit / Kontingent aufgebraucht
- Netzwerkfehler → Firewall/Proxy prüfen
