import os, sys, json, time
import requests

def main():
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_APIKEY") or ""
    model = os.getenv("OPENAI_MODEL", "gpt-5")
    if not api_key:
        print("ERROR: OPENAI_API_KEY fehlt in der Umgebung (.env).")
        sys.exit(2)

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a quick healthcheck."},
            {"role": "user", "content": "Say OK."}
        ],
        "max_tokens": 3,
        "temperature": 0.0,
    }

    try:
        t0 = time.time()
        r = requests.post(url, headers=headers, data=json.dumps(payload), timeout=20)
        dt = time.time() - t0
    except requests.exceptions.RequestException as e:
        print(f"NETWORK/REQUEST ERROR: {e}")
        sys.exit(3)

    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text}

    if r.status_code == 200 and "choices" in data:
        msg = data["choices"][0]["message"]["content"].strip()
        print(f"SUCCESS: OpenAI API antwortet in {dt:.2f}s; Model={model}; Msg='{msg}'")
        sys.exit(0)
    else:
        # häufige Fehler schöner darstellen
        err = data.get("error", {})
        code = err.get("code")
        etype = err.get("type")
        message = err.get("message") or data
        print("FAILED OpenAI API Check")
        print(f"HTTP {r.status_code} | type={etype} code={code}")
        print(f"message: {message}")
        if r.status_code == 401:
            print("→ Prüfe OPENAI_API_KEY (.env).")
        elif r.status_code == 404:
            print("→ Model-Name prüfen (OPENAI_MODEL in .env).")
        elif r.status_code == 429:
            print("→ Rate limit / Kontingent aufgebraucht.")
        sys.exit(1)

if __name__ == "__main__":
    main()
