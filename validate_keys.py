import os, base64
from dotenv import load_dotenv

load_dotenv(dotenv_path=r"C:\Bot\Kraken\.env")
secret = os.getenv("KRAKEN_FUTURES_API_SECRET", "")

try:
    base64.b64decode(secret, validate=True)
    print("Secret: gültiges Base64 ✔")
except Exception as e:
    print("Secret: KEIN gültiges Base64 ❌ ->", e)
