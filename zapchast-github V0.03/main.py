"""Railway / bitta servisda ishga tushirish: sayt (FastAPI) + Telegram bot bir joyda.

Quyidagi buyruqlarning ikkalasi ham ishlaydi (Railway `uvicorn main:app` ni o'zi tanlaydi):
    uvicorn main:app --host 0.0.0.0 --port $PORT
    python main.py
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

from app.main import app  # noqa: E402  (muhit o'zgaruvchilari yuqorida o'rnatilgandan keyin import qilinadi)


def run_bot():
    """Bot tushib qolsa, kutib qayta ishga tushiradi (sayt bundan mustaqil ishlayveradi)."""
    delay = 5
    while True:
        started = time.time()
        subprocess.call([sys.executable, "-m", "bot.bot"])
        delay = 5 if time.time() - started > 60 else min(delay * 2, 300)
        time.sleep(delay)


if os.getenv("BOT_TOKEN"):
    threading.Thread(target=run_bot, daemon=True).start()
else:
    print("BOT_TOKEN yo'q: faqat sayt ishga tushdi, bot o'chiq")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=port, proxy_headers=True, forwarded_allow_ips="*")
