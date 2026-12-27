# GitHub + Railway (sinov uchun, bitta servis)

Sayt va bot **bitta Railway servisida** ishlaydi: ildizdagi `main.py` ikkalasini ham ishga tushiradi.
Start buyrug'ini yozish shart emas, Railway `main.py` ni o'zi taniydi.

## 1. GitHub
1. ZIP'ni kompyuteringizda **oching** (Windows: o'ng tugma → *Extract All*).
2. Repo sahifasida *Add file → Upload files*, ochilgan papka **ichidagi** hamma fayl va papkalarni (`app`, `bot`, `web`, `main.py`, `requirements.txt` ...) sudrab tashlang. Papkaning o'zini emas, ichidagilarni.
3. Tekshiring: repo bosh sahifasida `main.py` va `requirements.txt` darhol ko'rinishi kerak. Papka ichida bo'lsa, Railway build xato beradi.
4. `.env` faylini yuklamang (u sirlarni saqlaydi; GitHub'ga faqat `.env.example` boradi).

## 2. Railway
1. *New Project → Deploy from GitHub repo* → repo.
2. *Settings → Networking → Generate Domain* (domenni oling, `PUBLIC_URL`/`WEBAPP_URL` uni o'zi oladi).
3. *Variables* bo'limiga kiriting:
```
SITE_NAME=asva.uz
BOT_TOKEN=...             (@BotFather bergan)
BOT_USERNAME=...          (bot username, "bot" bilan tugaydi, @ siz)
BOT_API_SECRET=...        (istalgan uzun tasodifiy qator)
ADMIN_TELEGRAM_IDS=...    (sizning Telegram ID, @userinfobot)
TOPUP_NOTE=...            (ixtiyoriy)
```
4. **Ma'lumotlar uchun volume (muhim):** *Volumes → New Volume*, mount path `/data`. Dastur `/data` ni o'zi topadi va baza hamda rasmlarni shu yerda saqlaydi. Volume'siz har deployda e'lonlar va rasmlar o'chadi.

## 3. Tekshirish
- `https://<domen>/api/config` JSON qaytarsa, sayt ishlayapti. `"login_enabled": true` bo'lsa, bot sozlamalari to'g'ri.
- *Deployments → View logs* da `Uvicorn running` va bot xatosiz bo'lishi kerak.
- Telegramda botga `/start`, `/balans` yozing; saytda «Kirish» ni sinang.

## Muammolar
| Belgi | Sabab |
|---|---|
| Build 2–3 soniyada qulaydi | Fayllar repo ildizida emas (yuqoridagi 3-band) |
| `login_enabled: false` | `BOT_USERNAME` yoki `BOT_API_SECRET` bo'sh |
| Bot «imzo xato» / javob bermaydi | `BOT_TOKEN` noto'g'ri; logda `Unauthorized` ko'rinadi |
| «Ilovani ochish» tugmasi yo'q | `WEBAPP_URL` `https://` bilan boshlanmaydi (Generate Domain qilinmagan) |
| E'lonlar deploydan keyin yo'qoldi | `/data` volume ulanmagan |

Railway krediti tugasa servis to'xtaydi. Doimiy ishlash uchun to'lovli reja yoki VPS (`INSTALL.md`) kerak.


## Sotuvchi hujjatlari

YTT/MCHJ hujjatlari `/data/private_docs` papkasida, ochiq rasmlardan (`/data/uploads`) alohida turadi va faqat `ADMIN_TELEGRAM_IDS` dagi moderatorlarga ko'rinadi. Volume (`/data`) ulanmagan bo'lsa, deploydan keyin o'chib ketadi. Boshqa papka kerak bo'lsa: `DOCS_DIR`.
