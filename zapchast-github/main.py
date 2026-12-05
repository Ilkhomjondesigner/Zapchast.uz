"""Railway / bitta servisda ishga tushirish: sayt (FastAPI) + Telegram bot bir joyda.

Railway ildizdagi main.py ni o'zi taniydi, alohida start buyrug'i kerak emas.
Lokal ishga tushirish:  python main.py
"""
import os
import subprocess
import sys
import threading
import time

port = int(os.getenv("PORT", "8000"))

# Railway bergan domen bo'lsa, URL'larni o'zi to'ldiramiz
dom = os.getenv("RAILWAY_PUBLIC_DOMAIN")
if dom:
    os.environ.setdefault("PUBLIC_URL", f"https://{dom}")
    os.environ.setdefault("WEBAPP_URL", f"https://{dom}")
os.environ.setdefault("API_URL", f"http://127.0.0.1:{port}")
# Volume /data ga ulangan bo'lsa, baza va rasmlar shu yerda saqlanadi (aks holda deploydan keyin o'chadi)
if os.path.isdir("/data"):
    os.environ.setdefault("DB_PATH", "/data/zapchast.db")
    os.environ.setdefault("UPLOAD_DIR", "/data/uploads")


def run_bot():
    """Bot tushib qolsa, kutib qayta ishga tushiradi (sayt bundan mustaqil ishlayveradi)."""
    delay = 5
    while True:
        started = time.time()
        subprocess.call([sys.executable, "-m", "bot.bot"])
        delay = 5 if time.time() - started > 60 else min(delay * 2, 300)
        time.sleep(delay)


if __name__ == "__main__":
    if os.getenv("BOT_TOKEN"):
        threading.Thread(target=run_bot, daemon=True).start()
    else:
        print("BOT_TOKEN yo'q: faqat sayt ishga tushdi, bot o'chiq")
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, proxy_headers=True, forwarded_allow_ips="*")
