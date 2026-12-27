import asyncio
import hashlib
import hmac
import html
import json
import math
import os
import re
import secrets
import statistics
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional
from urllib.parse import parse_qsl, quote

import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import legal
from .db import BASE, DOCS_DIR, UPLOAD_DIR, get_conn, init_db
from .regions import REGIONS, norm_city

WEB_DIR = BASE / "web"
MAX_IMAGES = 8
MAX_IMAGE_BYTES = 5 * 1024 * 1024
PAGE_SIZE = 20
SESSION_DAYS = 30
NONCE_TTL = 600          # bot orqali kirish havolasi 10 daqiqa yashaydi
MAX_PENDING_NONCES = 5000
MIN_COMPARE = 3          # narx solishtirish uchun kamida shuncha narxli e'lon kerak


# Sozlamalar muhit o'zgaruvchilaridan har chaqiruvda o'qiladi (testlar uchun qulay)
def bot_token() -> str: return os.getenv("BOT_TOKEN", "")
def bot_secret() -> str: return os.getenv("BOT_API_SECRET", "")
def bot_username() -> str: return os.getenv("BOT_USERNAME", "").lstrip("@")
def public_url() -> str: return os.getenv("PUBLIC_URL", "").rstrip("/")
def admin_ids() -> set[int]:
    """Moderatorlar: ADMIN_TELEGRAM_IDS=123456,789012 (Telegram ID'lar, @userinfobot dan bilib olinadi)."""
    return {int(x) for x in re.findall(r"\d+", os.getenv("ADMIN_TELEGRAM_IDS", ""))}
def _int_env(name: str, default: int, lo: int = 0) -> int:
    try:
        return max(lo, int(os.getenv(name, str(default))))
    except ValueError:
        return default
def ttl_days() -> int:
    """E'lon necha kun faol turadi (narxlar eskirmasligi uchun)."""
    return _int_env("LISTING_TTL_DAYS", 30, 2)
def remind_days() -> int:
    return min(_int_env("LISTING_REMIND_DAYS", 3, 1), ttl_days() - 1)
def site_name() -> str:
    """Sayt nomi (odatda domen), masalan arzonqism.uz. .env dagi SITE_NAME."""
    return (os.getenv("SITE_NAME") or "ASVA").strip()[:40] or "ASVA"


def top_price() -> int:
    """TOP ning bir kunlik narxi (so'm)."""
    return _int_env("TOP_PRICE_PER_DAY", 5000, 0)
TOP_MIN_DAYS, TOP_MAX_DAYS = 3, 7
SALE_MAX_DAYS = 30
RENEW_WINDOW = 7   # muddat tugashiga shuncha kun qolganda ham yangilash mumkin
def autohide_threshold() -> int:
    """Shuncha xaridor shikoyat qilsa e'lon vaqtincha yashiriladi (0 = o'chirilgan)."""
    try:
        return max(0, int(os.getenv("REPORT_AUTOHIDE", "3")))
    except ValueError:
        return 3


_last_sweep = 0.0


def notify(c, user_id: int, kind: str, title: str, body: str = "", link: str = "") -> None:
    """Sayt ichidagi bildirishnoma (qo'ng'iroqcha). Bot xabarlaridan mustaqil."""
    c.execute("INSERT INTO notifications (user_id, kind, title, body, link) VALUES (?,?,?,?,?)",
              (user_id, kind, title[:120], body[:300], link[:120]))


def expire_old(force: bool = False) -> dict:
    """Muddati o'tgan e'lonlarni 'expired' qiladi va tugashiga oz qolganlarni eslatma uchun qaytaradi."""
    global _last_sweep
    now = time.time()
    if not force and now - _last_sweep < 60:
        return {"expired": [], "warn": []}
    _last_sweep = now
    ttl, remind = ttl_days(), remind_days()
    with get_conn() as c:
        q = """SELECT l.id, l.title, l.user_id AS uid, u.telegram_id AS tg FROM listings l JOIN users u ON u.id=l.user_id
               WHERE l.status='active' AND {extra} l.refreshed_at < datetime('now', ?)"""
        expired = [dict(r) for r in c.execute(q.format(extra=""), (f"-{ttl} days",))]
        c.execute("UPDATE listings SET status='expired' WHERE status='active' AND refreshed_at < datetime('now', ?)", (f"-{ttl} days",))
        c.execute("UPDATE listings SET price=old_price, old_price=0, sale_until=NULL WHERE old_price>price AND sale_until IS NOT NULL AND sale_until <= datetime('now')")   # chegirma tugadi: oddiy narx qaytadi
        c.execute("DELETE FROM notifications WHERE created_at < datetime('now', '-60 days')")
        warn = [dict(r) for r in c.execute(q.format(extra="l.warned=0 AND"), (f"-{ttl - remind} days",))]
        c.execute("UPDATE listings SET warned=1 WHERE status='active' AND warned=0 AND refreshed_at < datetime('now', ?)", (f"-{ttl - remind} days",))
    return {"expired": expired, "warn": warn}


async def sweep_and_notify(force: bool = False) -> None:
    res = expire_old(force)
    link = f"{public_url()}/#/my" if public_url() else ""
    tail = f"\nYangilash: {link}" if link else ""
    with get_conn() as c:
        for x in res["warn"]:
            notify(c, x["uid"], "expiry", "E'lon muddati tugayapti", f"«{x['title']}»: {remind_days()} kundan keyin tugaydi. Narxni tasdiqlab yangilang.", "#/my/active")
        for x in res["expired"]:
            notify(c, x["uid"], "expiry", "E'lon muddati tugadi", f"«{x['title']}» endi ko'rsatilmayapti. Yangilasangiz qaytadan chiqadi.", "#/my/inactive")
    for x in res["warn"]:
        await tg_send(x["tg"], f"⏳ «{html.escape(x['title'])}» e'loningiz {remind_days()} kundan keyin tugaydi. Narx hali amalmi? Yangilab qo'ying.{tail}")
    for x in res["expired"]:
        await tg_send(x["tg"], f"⌛ «{html.escape(x['title'])}» e'loningiz muddati tugadi va endi ko'rsatilmayapti. Yangilasangiz qaytadan chiqadi.{tail}")


RATE_ASK_AFTER_DAYS = 2     # xaridor sotuvchiga yozgandan shuncha kun o'tgach baho so'raladi
RATE_ASK_MAX_AGE = 14       # undan eski bog'lanishlar uchun so'ralmaydi (eski bazada spam bo'lmasin)


def due_rate_asks() -> list[dict]:
    """Baho so'raladigan (xaridor, sotuvchi) juftliklari. Har juftlik uchun bir marta; allaqachon baholagan yoki bloklanganlar o'tkazib yuboriladi."""
    with get_conn() as c:
        rows = c.execute("""SELECT t.buyer_id, l.user_id AS seller_id, MIN(l.title) AS title, MIN(t.listing_id) AS listing_id,
                                   b.telegram_id AS buyer_tg, s.first_name AS seller_name, s.last_name AS seller_last
                            FROM leads t JOIN listings l ON l.id=t.listing_id
                            JOIN users b ON b.id=t.buyer_id JOIN users s ON s.id=l.user_id
                            WHERE t.asked=0 AND t.created_at < datetime('now', ?) AND t.created_at > datetime('now', ?)
                              AND b.banned=0 AND s.banned=0
                              AND NOT EXISTS (SELECT 1 FROM reviews r WHERE r.seller_id=l.user_id AND r.buyer_id=t.buyer_id)
                            GROUP BY t.buyer_id, l.user_id""", (f"-{RATE_ASK_AFTER_DAYS} days", f"-{RATE_ASK_MAX_AGE} days")).fetchall()
        out = [dict(r) for r in rows]
        c.execute("""UPDATE leads SET asked=1 WHERE asked=0 AND created_at < datetime('now', ?)""", (f"-{RATE_ASK_AFTER_DAYS} days",))
    return out


def rate_keyboard(seller_id: int) -> dict:
    return {"inline_keyboard": [[{"text": "★" * n, "callback_data": f"rate:{seller_id}:{n}"} for n in range(1, 6)]]}


async def send_rate_asks() -> None:
    for x in due_rate_asks():
        name = f"{x['seller_name']} {x['seller_last']}".strip()
        await tg_send(x["buyer_tg"], f"⭐ <b>{html.escape(name)}</b> bilan «{html.escape(x['title'])}» bo'yicha gaplashdingizmi?\n"
                                     f"Sotuvchini baholang, bu boshqa xaridorlarga yordam beradi:", rate_keyboard(x["seller_id"]))
        await asyncio.sleep(0.05)


async def _sweeper():
    while True:
        try:
            await sweep_and_notify(force=True)
            await send_rate_asks()
        except Exception:   # tozalash vazifasi hech qachon to'xtab qolmasin
            pass
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    task = asyncio.create_task(_sweeper())
    yield
    task.cancel()


app = FastAPI(title=os.getenv("SITE_NAME", "ASVA"), lifespan=lifespan)


# ---------- Telegram: imzo tekshiruvi ----------
def verify_init_data(init_data: str, token: str, max_age: int = 86400) -> dict:
    """Telegram Mini App initData imzosini tekshiradi (HMAC-SHA256, 'WebAppData' kaliti).
    https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app"""
    if not token:
        raise HTTPException(503, "Telegram bot sozlanmagan (BOT_TOKEN)")
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    got = pairs.pop("hash", "")
    if not got:
        raise HTTPException(401, "Telegram ma'lumoti noto'g'ri")
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, got):
        raise HTTPException(401, "Telegram imzosi noto'g'ri")
    try:
        if time.time() - int(pairs.get("auth_date", "0")) > max_age:
            raise HTTPException(401, "Telegram sessiyasi eskirgan, ilovani qayta oching")
        tg = json.loads(pairs["user"])
        int(tg["id"])
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(401, "Telegram ma'lumoti noto'g'ri")
    return tg


def upsert_user(c, tg: dict) -> int:
    c.execute(
        """INSERT INTO users (telegram_id, first_name, last_name, username) VALUES (?,?,?,?)
           ON CONFLICT(telegram_id) DO UPDATE SET first_name=excluded.first_name,
             last_name=excluded.last_name, username=excluded.username""",
        (int(tg["id"]), (tg.get("first_name") or "")[:64], (tg.get("last_name") or "")[:64],
         (tg.get("username") or "")[:64]),
    )
    return c.execute("SELECT id FROM users WHERE telegram_id=?", (int(tg["id"]),)).fetchone()[0]


def public_user(u) -> dict:
    name = f"{u['first_name']} {u['last_name']}".strip() or u["username"] or "Foydalanuvchi"
    ks = u.keys()
    return {"id": u["id"], "name": name, "username": u["username"], "is_admin": u["telegram_id"] in admin_ids(),
            "avatar": u["avatar"] if "avatar" in ks else "", "banner": u["banner"] if "banner" in ks else "",
            "verified": bool(u["verified"]) if "verified" in ks else False}


def make_session(c, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    c.execute("INSERT INTO sessions (token, user_id) VALUES (?,?)", (token, user_id))
    c.execute("DELETE FROM sessions WHERE created_at < datetime('now', ?)", (f"-{SESSION_DAYS} days",))
    return token


def current_user(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Telegram orqali kiring")
    with get_conn() as c:
        row = c.execute(
            """SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id
               WHERE s.token=? AND s.created_at >= datetime('now', ?)""",
            (authorization[7:], f"-{SESSION_DAYS} days"),
        ).fetchone()
    if not row:
        raise HTTPException(401, "Sessiya tugagan, qayta kiring")
    if row["banned"]:
        raise HTTPException(403, "Akkauntingiz bloklangan")
    return {**public_user(row), "telegram_id": row["telegram_id"]}


def optional_user(authorization: Optional[str] = Header(None)):
    try:
        return current_user(authorization)
    except HTTPException:
        return None


async def tg_send(chat_id: int, text: str, markup: dict | None = None) -> bool:
    """Botdan xabar yuborish (best-effort). Yetib bormasa False."""
    token = bot_token()
    if not token:
        return False
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True,
                      **({"reply_markup": markup} if markup else {})},
            )
        return r.status_code == 200
    except httpx.HTTPError:
        return False


async def tg_order_msg(chat_id: int, text: str, photos: list[str], markup: dict | None = None) -> None:
    """Buyurtma xabari: mahsulot rasmlari (fayldan yuklanadi, ochiq URL kerak emas) + matn. Rasm yuborilmasa oddiy matn ketadi."""
    token = bot_token()
    if not token:
        return
    paths = [p for p in (UPLOAD_DIR / n for n in photos[:10]) if p.is_file()]
    base = f"https://api.telegram.org/bot{token}"
    sent_text = False
    try:
        async with httpx.AsyncClient(timeout=25) as client:
            if len(paths) == 1:
                data = {"chat_id": chat_id}
                if len(text) <= 1000:
                    data.update({"caption": text, "parse_mode": "HTML"})
                    if markup:
                        data["reply_markup"] = json.dumps(markup)
                    sent_text = True
                r = await client.post(f"{base}/sendPhoto", data=data, files={"photo": (paths[0].name, paths[0].read_bytes())})
                if r.status_code != 200:
                    sent_text = False
            elif len(paths) > 1:
                media = [{"type": "photo", "media": f"attach://f{i}"} for i in range(len(paths))]
                await client.post(f"{base}/sendMediaGroup", data={"chat_id": chat_id, "media": json.dumps(media)},
                                  files={f"f{i}": (p.name, p.read_bytes()) for i, p in enumerate(paths)})
    except (httpx.HTTPError, OSError):
        pass
    if not sent_text:
        await tg_send(chat_id, text, markup)


# ---------- sozlamalar va kirish ----------
@app.get("/api/config")
def config():
    return {
        "site_name": site_name(),
        "bot_username": bot_username(),
        "login_enabled": bool(bot_username() and bot_secret()),
        "webapp_enabled": bool(bot_token()),
        "top_price_per_day": top_price(), "top_days": [TOP_MIN_DAYS, TOP_MAX_DAYS],
        "topup_note": os.getenv("TOPUP_NOTE", ""),
    }


class WebAppAuth(BaseModel):
    init_data: str = Field(min_length=10, max_length=4096)


@app.post("/api/auth/telegram-webapp")
def auth_webapp(body: WebAppAuth):
    """Telegram ichida (Mini App) ochilganda: imzolangan initData bilan kirish."""
    tg = verify_init_data(body.init_data, bot_token())
    with get_conn() as c:
        uid = upsert_user(c, tg)
        u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if u["banned"]:
            raise HTTPException(403, "Akkauntingiz bloklangan")
        token = make_session(c, uid)
    return {"token": token, "user": public_user(u)}


@app.post("/api/auth/nonce")
def new_nonce():
    """Saytdan kirish: sayt bir martalik kod oladi va foydalanuvchini botga yo'naltiradi."""
    if not (bot_username() and bot_secret()):
        raise HTTPException(503, "Telegram bot hali sozlanmagan")
    with get_conn() as c:
        c.execute("DELETE FROM login_nonces WHERE created_at < datetime('now', ?)", (f"-{NONCE_TTL} seconds",))
        if c.execute("SELECT COUNT(*) FROM login_nonces").fetchone()[0] >= MAX_PENDING_NONCES:
            raise HTTPException(429, "Juda ko'p urinish, birozdan keyin qayta urining")
        nonce = secrets.token_urlsafe(24)
        c.execute("INSERT INTO login_nonces (nonce) VALUES (?)", (nonce,))
    return {"nonce": nonce, "url": f"https://t.me/{bot_username()}?start=login_{nonce}", "expires_in": NONCE_TTL}


@app.get("/api/auth/nonce/{nonce}")
def poll_nonce(nonce: str):
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM login_nonces WHERE nonce=? AND created_at >= datetime('now', ?)",
            (nonce, f"-{NONCE_TTL} seconds"),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Kirish havolasi eskirgan, qaytadan urinib ko'ring")
        if row["user_id"] is None:
            return {"status": "pending"}
        # bir martalik: olingach o'chiriladi
        c.execute("DELETE FROM login_nonces WHERE nonce=?", (nonce,))
        u = c.execute("SELECT * FROM users WHERE id=?", (row["user_id"],)).fetchone()
        if u["banned"]:
            raise HTTPException(403, "Akkauntingiz bloklangan")
        token = make_session(c, row["user_id"])
    return {"status": "ok", "token": token, "user": public_user(u)}


class BotUser(BaseModel):
    id: int
    first_name: str = ""
    last_name: Optional[str] = ""
    username: Optional[str] = ""


@app.post("/api/auth/nonce/{nonce}/confirm")
def confirm_nonce(nonce: str, tg: BotUser, x_bot_secret: str = Header("")):
    """Faqat bot chaqiradi (umumiy sir bilan): foydalanuvchi botda START bosganda."""
    if not bot_secret() or not hmac.compare_digest(x_bot_secret, bot_secret()):
        raise HTTPException(403, "Ruxsat yo'q")
    with get_conn() as c:
        row = c.execute(
            "SELECT 1 FROM login_nonces WHERE nonce=? AND user_id IS NULL AND created_at >= datetime('now', ?)",
            (nonce, f"-{NONCE_TTL} seconds"),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Kod eskirgan yoki ishlatilgan")
        uid = upsert_user(c, tg.model_dump())
        c.execute("UPDATE login_nonces SET user_id=? WHERE nonce=?", (uid, nonce))
    return {"ok": True}


@app.get("/api/me")
def me(user=Depends(current_user)):
    with get_conn() as c:
        bal = c.execute("SELECT balance FROM users WHERE id=?", (user["id"],)).fetchone()[0]
    return {**{k: user[k] for k in ("id", "name", "username", "is_admin", "avatar", "banner", "verified")}, "balance": bal}


@app.delete("/api/me")
def delete_me(user=Depends(current_user)):
    """Hisobni butunlay o'chirish: foydalanuvchi va unga bog'liq hamma yozuv (ON DELETE CASCADE) hamda rasm fayllari."""
    with get_conn() as c:
        u = c.execute("SELECT avatar, banner FROM users WHERE id=?", (user["id"],)).fetchone()
        files = [r[0] for r in c.execute("SELECT i.filename FROM images i JOIN listings l ON l.id=i.listing_id WHERE l.user_id=?", (user["id"],))]
        docs = [r[0] for r in c.execute("SELECT filename FROM verify_docs WHERE user_id=?", (user["id"],))]
        c.execute("DELETE FROM users WHERE id=?", (user["id"],))
    for n in files + [u["avatar"], u["banner"]]:
        if n:
            (UPLOAD_DIR / n).unlink(missing_ok=True)
    for n in docs:
        (DOCS_DIR / n).unlink(missing_ok=True)
    return {"ok": True}


# ---------- kategoriyalar ----------
@app.get("/api/categories")
def categories():
    with get_conn() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM categories ORDER BY sort, id")]
    tops = [r for r in rows if r["parent_id"] is None]
    for t in tops:
        t["children"] = [r for r in rows if r["parent_id"] == t["id"]]
    return tops


# ---------- e'lonlar ----------
class ListingIn(BaseModel):
    title: str = Field(min_length=5, max_length=100)
    description: str = Field(default="", max_length=3000)
    price: int = Field(ge=0, le=10_000_000_000)
    condition: Literal["new", "used"] = "used"
    brand: str = Field(default="", max_length=50)
    city: str = Field(min_length=2, max_length=50)          # viloyat
    district: str = Field(default="", max_length=50)        # tuman (ixtiyoriy)
    category_id: int
    sale_price: int = Field(default=0, ge=0, le=10_000_000_000)  # chegirma narxi (0 = chegirma yo'q); price = oddiy narx
    sale_days: int = Field(default=0, ge=0, le=SALE_MAX_DAYS)    # chegirma necha kun davom etadi


def check_place(city: str, district: str) -> tuple[str, str]:
    region = norm_city(city)
    if not region:
        raise HTTPException(422, "Viloyatni ro'yxatdan tanlang")
    district = district.strip()
    if district and district not in REGIONS[region]:
        raise HTTPException(422, "Tuman tanlangan viloyatga mos emas")
    return region, district


@app.get("/api/regions")
def regions():
    return REGIONS


def check_sale(regular: int, sale_price: int, days: int) -> None:
    """regular: oddiy narx; sale_price: chegirmadagi (arzonroq) narx. Bazada price=chegirma narxi, old_price=oddiy narx."""
    if sale_price or days:
        if regular <= 0:
            raise HTTPException(422, "Chegirma uchun narxni kiriting")
        if sale_price <= 0:
            raise HTTPException(422, "Chegirma narxini kiriting")
        if sale_price >= regular:
            raise HTTPException(422, "Chegirma narxi oddiy narxdan past bo'lishi kerak")
        if regular > sale_price * 10:
            raise HTTPException(422, "Chegirma narxi haddan tashqari past")
        if not 1 <= days <= SALE_MAX_DAYS:
            raise HTTPException(422, f"Chegirma muddati 1 dan {SALE_MAX_DAYS} kungacha")


SALE_ON = "(l.old_price > l.price AND l.price > 0 AND l.sale_until > datetime('now'))"
LISTING_SELECT = """
SELECT l.id, l.title, l.price, l.condition, l.brand, l.city, l.district, l.status, l.views, l.created_at, l.refreshed_at,
       l.category_id, c.name AS category_name, c.slug AS category_slug, l.user_id,
       (SELECT filename FROM images WHERE listing_id=l.id ORDER BY id LIMIT 1) AS cover,
       COALESCE(l.status='active' AND l.top_until > datetime('now'), 0) AS is_top, l.top_until,
       CASE WHEN l.old_price > l.price AND l.price > 0 AND l.sale_until > datetime('now') THEN l.old_price END AS old_price,
       CASE WHEN l.old_price > l.price AND l.price > 0 AND l.sale_until > datetime('now') THEN l.sale_until END AS sale_until,
       (SELECT ROUND(AVG(rating), 1) FROM reviews WHERE seller_id=l.user_id) AS seller_avg,
       (SELECT COUNT(*) FROM reviews WHERE seller_id=l.user_id) AS seller_cnt
FROM listings l JOIN categories c ON c.id = l.category_id
"""


def with_media(c, rows) -> list[dict]:
    """Kartalar uchun: 4 tagacha rasm va sotuvchi ismi (ro'yxatda qo'shimcha so'rovsiz ko'rsatish uchun)."""
    out = [dict(r) for r in rows]
    if not out:
        return out
    uids = {d["user_id"] for d in out}
    pu = {u["id"]: public_user(u) for u in c.execute(f"SELECT * FROM users WHERE id IN ({','.join('?' * len(uids))})", list(uids))}
    users = {i: v["name"] for i, v in pu.items()}
    for d in out:
        d["seller_verified"] = bool(pu.get(d["user_id"], {}).get("verified"))
        d["images"] = [x[0] for x in c.execute("SELECT filename FROM images WHERE listing_id=? ORDER BY id LIMIT 4", (d["id"],))]
        d["seller_name"] = users.get(d["user_id"], "")
    return out


def like_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def price_stats(prices: list[int]) -> Optional[dict]:
    """Narxi ko'rsatilgan e'lonlar bo'yicha min / o'rtacha (median) / max. 0 = «kelishiladi», hisobga olinmaydi."""
    p = [x for x in prices if x > 0]
    if not p:
        return None
    return {"count": len(p), "min": min(p), "max": max(p), "median": int(statistics.median(p))}


@app.get("/api/listings")
def search_listings(
    q: str = "",
    category: str = "",
    condition: Optional[Literal["new", "used"]] = None,
    city: str = "",
    district: str = "",
    min_price: Optional[int] = Query(None, ge=0),
    max_price: Optional[int] = Query(None, ge=0),
    sort: Literal["new", "price_asc", "price_desc"] = "new",
    user_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    tasks: BackgroundTasks = None,
    viewer=Depends(optional_user),
):
    if viewer and q.strip():   # kirgan foydalanuvchining qidiruvlari «Sizga» lentasini shaxsiylashtiradi
        record_search(viewer["id"], q.strip()[:60])
    if tasks is not None:   # eskirgan e'lonlar qidiruvga tushmasligi uchun (1 daqiqada ko'pi bilan bir marta)
        tasks.add_task(sweep_and_notify)
    where, args = ["l.status = 'active'"], []
    if q.strip():
        like = f"%{like_escape(q.strip())}%"
        where.append("(l.title LIKE ? ESCAPE '\\' OR l.description LIKE ? ESCAPE '\\' OR l.brand LIKE ? ESCAPE '\\')")
        args += [like, like, like]
    if category:
        where.append("(c.slug = ? OR c.parent_id = (SELECT id FROM categories WHERE slug = ?))")
        args += [category, category]
    if condition:
        where.append("l.condition = ?")
        args.append(condition)
    if city:
        where.append("l.city = ?")
        args.append(norm_city(city) or city)
    if district:
        where.append("l.district = ?")
        args.append(district)
    if min_price is not None:
        where.append("l.price >= ?")
        args.append(min_price)
    if max_price is not None:
        where.append("l.price <= ?")
        args.append(max_price)
    if user_id is not None:
        where.append("l.user_id = ?")
        args.append(user_id)
    # «Kelishiladi» (narx 0) arzon tartibda ham oxirga tushadi — aks holda ro'yxatni egallab oladi
    # TOP e'lonlar faqat «yangi» tartibida tepaga qadaladi; arzon-qimmat tartibi va narx statistikasi halol qoladi
    order = {"new": "COALESCE(l.top_until > datetime('now'), 0) DESC, l.refreshed_at DESC, l.id DESC", "price_asc": "(l.price = 0), l.price ASC, l.id DESC", "price_desc": "l.price DESC, l.id DESC"}[sort]
    cond = " WHERE " + " AND ".join(where)
    with get_conn() as c:
        total = c.execute("SELECT COUNT(*) FROM listings l JOIN categories c ON c.id=l.category_id" + cond, args).fetchone()[0]
        prices = [r[0] for r in c.execute(
            "SELECT l.price FROM listings l JOIN categories c ON c.id=l.category_id" + cond + " AND l.price > 0 LIMIT 5000", args)]
        rows = c.execute(
            LISTING_SELECT + cond + f" ORDER BY {order} LIMIT ? OFFSET ?", args + [PAGE_SIZE, (page - 1) * PAGE_SIZE]
        ).fetchall()
        # narx tartibida TOP e'lonlar alohida qatorda (tasodifiy aylanadi), asosiy ro'yxat va statistika o'zgarmaydi
        top = []
        if sort != "new" and page == 1:
            top = with_media(c, c.execute(LISTING_SELECT + cond + " AND l.top_until > datetime('now') ORDER BY RANDOM() LIMIT 4", args).fetchall())
        items = with_media(c, rows)
    return {
        "top": top,
        "items": items,
        "total": total,
        "page": page,
        "pages": max(1, -(-total // PAGE_SIZE)),
        "stats": price_stats(prices),
    }


def follow_state(c, viewer, seller_id: int) -> dict:
    n = c.execute("SELECT COUNT(*) FROM follows WHERE seller_id=?", (seller_id,)).fetchone()[0]
    mine = bool(viewer) and c.execute("SELECT 1 FROM follows WHERE follower_id=? AND seller_id=?", (viewer["id"], seller_id)).fetchone() is not None
    return {"followers": n, "following": mine}


def seller_rating(c, seller_id: int) -> dict:
    r = c.execute("SELECT COUNT(*), AVG(rating) FROM reviews WHERE seller_id=?", (seller_id,)).fetchone()
    return {"rating_count": r[0], "rating_avg": round(r[1], 1) if r[0] else None}


def review_state(c, viewer, seller_id: int) -> dict:
    """Xaridor sotuvchining biror e'loni bo'yicha unga yozgan bo'lsagina sharh qoldira oladi."""
    if not viewer or viewer["id"] == seller_id:
        return {"can": False, "mine": None}
    lead = c.execute("""SELECT 1 FROM leads t JOIN listings l ON l.id=t.listing_id
                        WHERE t.buyer_id=? AND l.user_id=? LIMIT 1""", (viewer["id"], seller_id)).fetchone()
    mine = c.execute("SELECT rating, comment FROM reviews WHERE seller_id=? AND buyer_id=?", (seller_id, viewer["id"])).fetchone()
    return {"can": bool(lead), "mine": dict(mine) if mine else None}


def record_search(uid: int, q: str) -> None:
    with get_conn() as c:
        c.execute("DELETE FROM searches WHERE user_id=? AND q=? COLLATE NOCASE", (uid, q))
        c.execute("INSERT INTO searches (user_id, q) VALUES (?,?)", (uid, q))
        c.execute("DELETE FROM searches WHERE user_id=? AND id NOT IN (SELECT id FROM searches WHERE user_id=? ORDER BY id DESC LIMIT 20)", (uid, uid))


def days_left(ts: str) -> int:
    dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    left = (dt + timedelta(days=ttl_days()) - datetime.now(timezone.utc)).total_seconds() / 86400
    return max(0, math.ceil(left))


def market_position(c, listing: dict) -> dict:
    """Shu toifa va holatdagi boshqa e'lonlarga nisbatan narx o'rni."""
    rows = [r[0] for r in c.execute(
        "SELECT price FROM listings WHERE status='active' AND category_id=? AND condition=? AND price>0 AND id<>?",
        (listing["category_id"], listing["condition"], listing["id"]),
    )]
    st = price_stats(rows) or {"count": 0, "min": 0, "max": 0, "median": 0}
    st["enough"] = st["count"] >= MIN_COMPARE and listing["price"] > 0
    st["cheaper_than_pct"] = round(100 * sum(1 for p in rows if p > listing["price"]) / len(rows)) if rows else 0
    return st


@app.get("/api/listings/{lid}")
def get_listing(lid: int, viewer=Depends(optional_user)):
    with get_conn() as c:
        c.execute("UPDATE listings SET views = views + 1 WHERE id=? AND status='active'", (lid,))
        c.commit()   # yozish qulfini darhol bo'shatamiz: qolgan so'rovlar faqat o'qiydi
        row = c.execute(LISTING_SELECT.replace("SELECT l.id,", "SELECT l.description, l.id,") + " WHERE l.id=?", (lid,)).fetchone()
        if not row:
            raise HTTPException(404, "E'lon topilmadi")
        d = dict(row)
        # Yashirilgan e'lonni faqat egasi va moderator ko'radi
        if d["status"] in ("hidden", "expired") and not (viewer and (viewer["id"] == d["user_id"] or viewer["is_admin"])):
            raise HTTPException(404, "E'lon muddati tugagan" if d["status"] == "expired" else "E'lon topilmadi")
        d["images"] = [r[0] for r in c.execute("SELECT filename FROM images WHERE listing_id=? ORDER BY id", (lid,))]
        seller = c.execute("SELECT * FROM users WHERE id=?", (d["user_id"],)).fetchone()
        s = public_user(seller)
        # Sotuvchining Telegrami faqat tizimga kirganlarga ko'rinadi (spam va skreypingdan himoya)
        d["seller"] = {"id": seller["id"], "name": s["name"], "avatar": s["avatar"], "verified": s["verified"], "created_at": seller["created_at"],
                       "username": s["username"] if viewer else None, **seller_rating(c, seller["id"]),
                       **follow_state(c, viewer, seller["id"])}
        d["review"] = review_state(c, viewer, seller["id"])
        d["contact_locked"] = viewer is None
        d["is_favorite"] = bool(viewer and c.execute("SELECT 1 FROM favorites WHERE user_id=? AND listing_id=?", (viewer["id"], lid)).fetchone())
        d["is_owner"] = bool(viewer and viewer["id"] == d["user_id"])
        d["days_left"] = days_left(d["refreshed_at"])
        if viewer and viewer["id"] != d["user_id"] and d["status"] == "active":   # «Oxirgi ko'rilganlar»
            c.execute("""INSERT INTO views (user_id, listing_id, viewed_at) VALUES (?,?,strftime('%Y-%m-%d %H:%M:%f','now'))
                         ON CONFLICT(user_id, listing_id) DO UPDATE SET viewed_at=strftime('%Y-%m-%d %H:%M:%f','now')""", (viewer["id"], lid))
        d["market"] = market_position(c, d)
    return d


@app.post("/api/listings", status_code=201)
def create_listing(body: ListingIn, tasks: BackgroundTasks, user=Depends(current_user)):
    if not user["username"]:
        raise HTTPException(422, "E'lon berish uchun Telegramda username o'rnating (Sozlamalar → Username), so'ng qayta kiring")
    with get_conn() as c:
        if not c.execute("SELECT 1 FROM categories WHERE id=? AND parent_id IS NOT NULL", (body.category_id,)).fetchone():
            raise HTTPException(422, "Kategoriyani tanlang")
        check_sale(body.price, body.sale_price, body.sale_days)
        on = body.sale_price > 0 and body.sale_days > 0
        region, district = check_place(body.city, body.district)
        cur = c.execute(
            """INSERT INTO listings (user_id, category_id, title, description, price, condition, brand, city, district, refreshed_at, old_price, sale_until)
               VALUES (?,?,?,?,?,?,?,?,?, datetime('now'), ?, CASE WHEN ?>0 THEN datetime('now', ?) END)""",
            (user["id"], body.category_id, body.title.strip(), body.description.strip(), body.sale_price if on else body.price,
             body.condition, body.brand.strip(), region, district, body.price if on else 0, body.sale_days, f"+{body.sale_days} days"),
        )
        frows = c.execute("SELECT u.id, u.telegram_id FROM follows f JOIN users u ON u.id=f.follower_id WHERE f.seller_id=? AND u.banned=0 LIMIT 300", (user["id"],)).fetchall()
        followers = [r[1] for r in frows]
        shown = body.sale_price if on else body.price
        cost = f"{shown:,} so'm".replace(",", " ") if shown else "narx kelishiladi"
        for r in frows:
            notify(c, r[0], "new_listing", f"{user['name']} yangi e'lon qo'ydi", f"{body.title.strip()} · {cost}", f"#/listing/{cur.lastrowid}")
    if followers:
        tasks.add_task(notify_followers, followers, user["name"], cur.lastrowid, body.title.strip(), body.price)
    return {"id": cur.lastrowid}


def own_listing(c, lid: int, user) -> None:
    row = c.execute("SELECT user_id FROM listings WHERE id=?", (lid,)).fetchone()
    if not row:
        raise HTTPException(404, "E'lon topilmadi")
    if row["user_id"] != user["id"]:
        raise HTTPException(403, "Bu sizning e'loningiz emas")


def sniff_image(data: bytes) -> Optional[str]:
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


@app.post("/api/listings/{lid}/images", status_code=201)
async def upload_image(lid: int, file: UploadFile, user=Depends(current_user)):
    data = await file.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Rasm hajmi 5 MB dan oshmasin")
    ext = sniff_image(data)
    if not ext:
        raise HTTPException(415, "Faqat JPG, PNG yoki WEBP")
    with get_conn() as c:
        own_listing(c, lid, user)
        if c.execute("SELECT COUNT(*) FROM images WHERE listing_id=?", (lid,)).fetchone()[0] >= MAX_IMAGES:
            raise HTTPException(422, f"Eng ko'pi bilan {MAX_IMAGES} ta rasm")
        name = secrets.token_hex(12) + ext
        (UPLOAD_DIR / name).write_bytes(data)
        c.execute("INSERT INTO images (listing_id, filename) VALUES (?,?)", (lid, name))
    return {"filename": name}


class EditIn(BaseModel):
    title: str = Field(min_length=5, max_length=100)
    description: str = Field(default="", max_length=3000)
    price: int = Field(ge=0, le=10_000_000_000)
    condition: Literal["new", "used"] = "used"
    brand: str = Field(default="", max_length=50)
    city: str = Field(min_length=2, max_length=50)
    district: str = Field(default="", max_length=50)
    category_id: int


@app.put("/api/listings/{lid}")
def edit_listing(lid: int, body: EditIn, user=Depends(current_user)):
    """E'lon egasi xatolarni to'g'rilaydi. Holati (faol/yashirin), TOP va muddat o'zgarmaydi."""
    with get_conn() as c:
        own_listing(c, lid, user)
        if not c.execute("SELECT 1 FROM categories WHERE id=? AND parent_id IS NOT NULL", (body.category_id,)).fetchone():
            raise HTTPException(422, "Kategoriyani tanlang")
        region, district = check_place(body.city, body.district)
        old = c.execute("SELECT price, old_price FROM listings WHERE id=?", (lid,)).fetchone()
        c.execute("""UPDATE listings SET title=?, description=?, price=?, condition=?, brand=?, city=?, district=?, category_id=? WHERE id=?""",
                  (body.title.strip(), body.description.strip(), body.price, body.condition, body.brand.strip(),
                   region, district, body.category_id, lid))
        if body.price != old["price"] and old["old_price"] and old["old_price"] <= body.price:
            c.execute("UPDATE listings SET old_price=0, sale_until=NULL WHERE id=?", (lid,))   # narx oshib, chegirma mantiqsiz bo'lib qoldi
        elif body.price != old["price"] and old["old_price"] and (body.price <= 0 or old["old_price"] > body.price * 10):
            c.execute("UPDATE listings SET old_price=0, sale_until=NULL WHERE id=?", (lid,))
    return {"ok": True}


@app.delete("/api/listings/{lid}/images/{name}")
def delete_image(lid: int, name: str, user=Depends(current_user)):
    with get_conn() as c:
        own_listing(c, lid, user)
        if not c.execute("SELECT 1 FROM images WHERE listing_id=? AND filename=?", (lid, name)).fetchone():
            raise HTTPException(404, "Rasm topilmadi")
        c.execute("DELETE FROM images WHERE listing_id=? AND filename=?", (lid, name))
    (UPLOAD_DIR / name).unlink(missing_ok=True)
    return {"ok": True}


class StatusIn(BaseModel):
    status: Literal["active", "sold"]


@app.patch("/api/listings/{lid}/status")
def set_status(lid: int, body: StatusIn, user=Depends(current_user)):
    with get_conn() as c:
        own_listing(c, lid, user)
        cur_status = c.execute("SELECT status FROM listings WHERE id=?", (lid,)).fetchone()[0]
        if cur_status == "hidden":
            raise HTTPException(403, "E'lon moderator tekshiruvida, uni faollashtirib bo'lmaydi")
        if cur_status == "expired" and body.status == "active":
            raise HTTPException(409, "Muddati tugagan e'lonni «Yangilash» orqali qayta joylang")
        # qayta faollashtirilgan e'lon darhol qayta eskirib qolmasligi uchun muddat yangilanadi
        c.execute("UPDATE listings SET status=?, refreshed_at=CASE WHEN ?='active' THEN datetime('now') ELSE refreshed_at END, warned=0 WHERE id=?",
                  (body.status, body.status, lid))
    return {"ok": True}


class RenewIn(BaseModel):
    price: Optional[int] = Field(default=None, ge=0, le=10_000_000_000)


@app.post("/api/listings/{lid}/renew")
def renew_listing(lid: int, body: RenewIn, user=Depends(current_user)):
    """Muddati tugayotgan/tugagan e'lonni yangilash. Narxni tasdiqlash yoki o'zgartirish mumkin."""
    with get_conn() as c:
        own_listing(c, lid, user)
        row = c.execute("SELECT status, refreshed_at FROM listings WHERE id=?", (lid,)).fetchone()
        if row["status"] == "hidden":
            raise HTTPException(403, "E'lon moderator tekshiruvida")
        if row["status"] == "sold":
            raise HTTPException(409, "Sotilgan e'lonni yangilab bo'lmaydi")
        if row["status"] == "active" and days_left(row["refreshed_at"]) > RENEW_WINDOW:
            raise HTTPException(409, f"Hozircha yangilash shart emas: muddati tugashiga {RENEW_WINDOW} kundan ko'p qolgan")
        c.execute("UPDATE listings SET status='active', refreshed_at=datetime('now'), warned=0, price=COALESCE(?, price) WHERE id=?", (body.price, lid))
    return {"ok": True, "days_left": ttl_days()}


class SaleIn(BaseModel):
    sale_price: int = Field(gt=0, le=10_000_000_000)   # chegirmadagi narx
    days: int = Field(ge=1, le=SALE_MAX_DAYS)


@app.put("/api/listings/{lid}/sale")
def set_sale(lid: int, body: SaleIn, user=Depends(current_user)):
    """Sotuvchi e'longa chegirma qo'yadi: chegirmadagi (arzonroq) narx va muddat (kun).
    Oddiy narx old_price'da saqlanadi va chegirma tugagach (yoki bekor qilinganda) qaytariladi."""
    with get_conn() as c:
        own_listing(c, lid, user)
        row = c.execute("SELECT price, old_price, status FROM listings WHERE id=?", (lid,)).fetchone()
        if row["status"] != "active":
            raise HTTPException(409, "Chegirma faqat faol e'longa qo'yiladi")
        regular = row["old_price"] if row["old_price"] > row["price"] else row["price"]   # chegirma ketayotgan (yoki endigina tugagan) bo'lsa, oddiy narx old_price'da
        check_sale(regular, body.sale_price, body.days)
        c.execute("UPDATE listings SET price=?, old_price=?, sale_until=datetime('now', ?) WHERE id=?", (body.sale_price, regular, f"+{body.days} days", lid))
        t = c.execute("SELECT title FROM listings WHERE id=?", (lid,)).fetchone()["title"]
        for r in c.execute("SELECT f.follower_id FROM follows f JOIN users u ON u.id=f.follower_id WHERE f.seller_id=? AND u.banned=0 LIMIT 300", (user["id"],)).fetchall():
            notify(c, r[0], "sale", f"{user['name']}: aksiya!", f"{t}: {body.sale_price:,} so'm (oldin {regular:,}), {body.days} kun".replace(",", " "), f"#/listing/{lid}")
    return {"ok": True}


@app.delete("/api/listings/{lid}/sale")
def clear_sale(lid: int, user=Depends(current_user)):
    with get_conn() as c:
        own_listing(c, lid, user)
        c.execute("UPDATE listings SET price=CASE WHEN old_price>price THEN old_price ELSE price END, old_price=0, sale_until=NULL WHERE id=?", (lid,))   # oddiy narx qaytadi
    return {"ok": True}


@app.get("/api/sales")
def sales(limit: int = Query(12, ge=1, le=30)):
    """Bosh sahifadagi «Skidka / Aksiya»: tugashiga eng oz qolgani birinchi."""
    with get_conn() as c:
        rows = c.execute(LISTING_SELECT + f" WHERE l.status='active' AND {SALE_ON} ORDER BY l.sale_until ASC, l.id DESC LIMIT ?", (limit,)).fetchall()
        return {"items": with_media(c, rows)}


# ---------- profil rasmi va banner ----------
MAX_PROFILE_BYTES = 1024 * 1024   # brauzer allaqachon kichraytirib yuboradi


@app.post("/api/me/media/{kind}", status_code=201)
async def set_media(kind: Literal["avatar", "banner"], file: UploadFile, user=Depends(current_user)):
    data = await file.read(MAX_PROFILE_BYTES + 1)
    if len(data) > MAX_PROFILE_BYTES:
        raise HTTPException(413, "Rasm hajmi 1 MB dan oshmasin")
    ext = sniff_image(data)
    if not ext:
        raise HTTPException(415, "Faqat JPG, PNG yoki WEBP")
    name = secrets.token_hex(12) + ext
    (UPLOAD_DIR / name).write_bytes(data)
    with get_conn() as c:
        old = c.execute(f"SELECT {kind} FROM users WHERE id=?", (user["id"],)).fetchone()[0]
        c.execute(f"UPDATE users SET {kind}=? WHERE id=?", (name, user["id"]))
    if old:
        (UPLOAD_DIR / old).unlink(missing_ok=True)
    return {"filename": name}


@app.delete("/api/me/media/{kind}")
def delete_media(kind: Literal["avatar", "banner"], user=Depends(current_user)):
    with get_conn() as c:
        old = c.execute(f"SELECT {kind} FROM users WHERE id=?", (user["id"],)).fetchone()[0]
        c.execute(f"UPDATE users SET {kind}='' WHERE id=?", (user["id"],))
    if old:
        (UPLOAD_DIR / old).unlink(missing_ok=True)
    return {"ok": True}


# ---------- talab va takliflar ----------
FEEDBACK_KINDS = {"xato": "🐞 Xato", "taklif": "💡 Taklif", "shikoyat": "⚠️ Shikoyat", "savol": "❓ Savol"}
FEEDBACK_PER_DAY = 5


class FeedbackIn(BaseModel):
    kind: Literal["xato", "taklif", "shikoyat", "savol"] = "taklif"
    text: str = Field(min_length=10, max_length=1500)


@app.post("/api/feedback", status_code=201)
def send_feedback(body: FeedbackIn, tasks: BackgroundTasks, user=Depends(current_user)):
    with get_conn() as c:
        if c.execute("SELECT COUNT(*) FROM feedback WHERE user_id=? AND created_at > datetime('now', '-1 day')", (user["id"],)).fetchone()[0] >= FEEDBACK_PER_DAY:
            raise HTTPException(429, f"Bir kunda {FEEDBACK_PER_DAY} tadan ko'p murojaat yuborib bo'lmaydi")
        cur = c.execute("INSERT INTO feedback (user_id, kind, text) VALUES (?,?,?)", (user["id"], body.kind, body.text.strip()))
    who = f"{user['name']}" + (f" (@{user['username']})" if user["username"] else "")
    for aid in admin_ids():
        tasks.add_task(tg_send, aid, f"📨 <b>Yangi murojaat</b> — {FEEDBACK_KINDS[body.kind]}\n{html.escape(who)}\n\n{html.escape(body.text.strip()[:600])}\n\nSaytda: Moderatsiya → Talab va takliflar")
    return {"id": cur.lastrowid}


@app.get("/api/me/feedback")
def my_feedback(user=Depends(current_user)):
    with get_conn() as c:
        rows = c.execute("SELECT id, kind, text, status, reply, created_at, replied_at FROM feedback WHERE user_id=? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
    return [dict(r) for r in rows]


# ---------- bildirishnomalar ----------
@app.get("/api/me/notifications")
def my_notifications(limit: int = Query(50, ge=1, le=100), user=Depends(current_user)):
    with get_conn() as c:
        rows = c.execute("SELECT id, kind, title, body, link, is_read, created_at FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT ?", (user["id"], limit)).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/me/unread")
def my_unread(user=Depends(current_user)):
    with get_conn() as c:
        return {"unread": c.execute("SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0", (user["id"],)).fetchone()[0]}


@app.post("/api/me/notifications/read")
def read_notifications(user=Depends(current_user)):
    with get_conn() as c:
        c.execute("UPDATE notifications SET is_read=1 WHERE user_id=? AND is_read=0", (user["id"],))
    return {"ok": True}


# ---------- savat ----------
@app.get("/api/me/ids")
def my_ids(user=Depends(current_user)):
    with get_conn() as c:
        return {"favorites": [r[0] for r in c.execute("SELECT listing_id FROM favorites WHERE user_id=?", (user["id"],))],
                "cart": [r[0] for r in c.execute("SELECT listing_id FROM cart WHERE user_id=?", (user["id"],))]}


@app.get("/api/me/cart")
def my_cart(user=Depends(current_user)):
    with get_conn() as c:
        rows = c.execute(LISTING_SELECT.replace("SELECT l.id,", "SELECT k.qty AS qty, l.id,", 1) + " JOIN cart k ON k.listing_id=l.id WHERE k.user_id=? ORDER BY k.rowid DESC", (user["id"],)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            s = c.execute("SELECT * FROM users WHERE id=?", (d["user_id"],)).fetchone()
            d["seller_name"] = public_user(s)["name"]
            d["seller_verified"] = public_user(s)["verified"]
            d["available"] = d["status"] == "active"
            items.append(d)
    return items


@app.put("/api/me/cart/{lid}")
def cart_add(lid: int, user=Depends(current_user)):
    with get_conn() as c:
        row = c.execute("SELECT user_id, status FROM listings WHERE id=?", (lid,)).fetchone()
        if not row or row["status"] != "active":
            raise HTTPException(404, "E'lon topilmadi")
        if row["user_id"] == user["id"]:
            raise HTTPException(400, "O'z e'loningizni savatga qo'sha olmaysiz")
        if c.execute("SELECT COUNT(*) FROM cart WHERE user_id=?", (user["id"],)).fetchone()[0] >= 100:
            raise HTTPException(409, "Savat to'lgan (100 ta)")
        c.execute("INSERT OR IGNORE INTO cart (user_id, listing_id) VALUES (?,?)", (user["id"], lid))
    return {"ok": True}


class QtyIn(BaseModel):
    qty: int = Field(ge=1, le=99)


@app.patch("/api/me/cart/{lid}")
def cart_qty(lid: int, body: QtyIn, user=Depends(current_user)):
    with get_conn() as c:
        cur = c.execute("UPDATE cart SET qty=? WHERE user_id=? AND listing_id=?", (body.qty, user["id"], lid))
        if cur.rowcount == 0:
            raise HTTPException(404, "Savatda yo'q")
    return {"ok": True, "qty": body.qty}


@app.delete("/api/me/cart/{lid}")
def cart_remove(lid: int, user=Depends(current_user)):
    with get_conn() as c:
        c.execute("DELETE FROM cart WHERE user_id=? AND listing_id=?", (user["id"], lid))
    return {"ok": True}


@app.delete("/api/listings/{lid}")
def delete_listing(lid: int, user=Depends(current_user)):
    with get_conn() as c:
        own_listing(c, lid, user)
        names = [r[0] for r in c.execute("SELECT filename FROM images WHERE listing_id=?", (lid,))]
        c.execute("DELETE FROM listings WHERE id=?", (lid,))
    for n in names:
        (UPLOAD_DIR / n).unlink(missing_ok=True)
    return {"ok": True}


@app.get("/api/me/listings")
def my_listings(user=Depends(current_user)):
    with get_conn() as c:
        rows = c.execute(
            LISTING_SELECT.replace("SELECT l.id,", "SELECT (SELECT COUNT(*) FROM leads WHERE listing_id=l.id) AS leads, l.id,")
            + " WHERE l.user_id=? ORDER BY l.id DESC", (user["id"],)).fetchall()
    return [{**dict(r), "days_left": days_left(r["refreshed_at"]), "renew_window": RENEW_WINDOW} for r in rows]


# ---------- sotuvchiga yozish (lead) ----------
@app.post("/api/listings/{lid}/contact")
def contact_seller(lid: int, tasks: BackgroundTasks, qty: int = Query(1, ge=1, le=99), user=Depends(current_user)):
    """Xaridor «Sotuvchiga yozish»ni bosganda: sotuvchining Telegrami qaytadi, sotuvchiga botdan xabar ketadi.
    Bir xaridor bitta e'lon uchun faqat bir marta xabar yuboradi (spam yo'q)."""
    with get_conn() as c:
        row = c.execute(
            """SELECT l.id, l.title, l.status, u.id AS seller_id, u.telegram_id AS seller_tg, u.username
               FROM listings l JOIN users u ON u.id = l.user_id WHERE l.id=?""", (lid,)).fetchone()
        if not row:
            raise HTTPException(404, "E'lon topilmadi")
        if row["status"] in ("hidden", "expired"):
            raise HTTPException(404, "E'lon topilmadi yoki muddati tugagan")
        if row["seller_id"] == user["id"]:
            raise HTTPException(400, "Bu sizning e'loningiz")
        if not row["username"]:
            raise HTTPException(409, "Sotuvchining Telegram username'i yo'q, u bilan bog'lanib bo'lmaydi")
        cur = c.execute("INSERT OR IGNORE INTO leads (listing_id, buyer_id) VALUES (?,?)", (lid, user["id"]))
        is_new = cur.rowcount == 1
        if is_new:
            notify(c, row["seller_id"], "lead", f"{user['name']} e'loningiz bilan qiziqdi", f"«{row['title']}»" + (f", miqdor: {qty} dona" if qty > 1 else ""), f"#/listing/{lid}")
    if is_new:
        who = f"@{user['username']}" if user["username"] else f'<a href="tg://user?id={user["telegram_id"]}">{html.escape(user["name"])}</a>'
        link = f"{public_url()}/#/listing/{lid}" if public_url() else ""
        extra = f"Miqdor: {qty} dona.\n" if qty > 1 else ""
        text = (f"💬 <b>{html.escape(user['name'])}</b> ({who}) «{html.escape(row['title'])}» e'loningiz bilan qiziqdi.\n"
                f"{extra}Narx, to'lov va yetkazib berishni u bilan Telegramda kelishib oling.")
        if link:
            text += f"\n{link}"
        tasks.add_task(tg_send, row["seller_tg"], text)
    return {"username": row["username"], "new": is_new}


# ---------- buyurtma (savatdan: bitta yoki bir nechta mahsulot) ----------
def money(n: int) -> str:
    return f"{n:,}".replace(",", " ")


class OrderItem(BaseModel):
    listing_id: int
    qty: int = Field(default=1, ge=1, le=99)


class OrderIn(BaseModel):
    items: list[OrderItem] = Field(min_length=1, max_length=20)


MAX_ORDERS_PER_DAY = 30


@app.post("/api/orders")
def place_order(body: OrderIn, tasks: BackgroundTasks, user=Depends(current_user)):
    """Xaridor bir yoki bir nechta mahsulotga «Buyurtma berish»ni bosganda. Mahsulotlar sotuvchi bo'yicha guruhlanadi:
    har bir sotuvchiga rasm + nom + soni + narx bilan botdan xabar ketadi, xaridorga ham xuddi shu nusxa keladi
    (sotuvchiga Telegramda yozish tugmasi bilan)."""
    groups: dict[int, dict] = {}
    skipped: list[dict] = []
    seen: set[int] = set()
    with get_conn() as c:
        done = c.execute("SELECT COUNT(*) FROM orders WHERE buyer_id=? AND created_at >= datetime('now','-1 day')", (user["id"],)).fetchone()[0]
        if done >= MAX_ORDERS_PER_DAY:
            raise HTTPException(429, "Bugun juda ko'p buyurtma yubordingiz, ertaroq urinib ko'ring")
        for it in body.items:
            if it.listing_id in seen:
                continue
            seen.add(it.listing_id)
            r = c.execute("""SELECT l.id, l.title, l.price, l.status, l.user_id, u.telegram_id AS seller_tg, u.telegram_id, u.id AS uid, u.username, u.first_name, u.last_name
                             FROM listings l JOIN users u ON u.id=l.user_id WHERE l.id=?""", (it.listing_id,)).fetchone()
            if not r or r["status"] != "active":
                skipped.append({"listing_id": it.listing_id, "title": r["title"] if r else "", "reason": "Mavjud emas"})
            elif r["user_id"] == user["id"]:
                skipped.append({"listing_id": r["id"], "title": r["title"], "reason": "Bu sizning e'loningiz"})
            elif not r["username"]:
                skipped.append({"listing_id": r["id"], "title": r["title"], "reason": "Sotuvchining Telegram username'i yo'q"})
            else:
                img = c.execute("SELECT filename FROM images WHERE listing_id=? ORDER BY id LIMIT 1", (r["id"],)).fetchone()
                g = groups.setdefault(r["user_id"], {"seller_id": r["user_id"], "tg": r["seller_tg"], "username": r["username"],
                                                     "name": (f"{r['first_name']} {r['last_name']}".strip() or r['username'] or 'Foydalanuvchi'), "items": []})
                g["items"].append({"id": r["id"], "title": r["title"], "price": r["price"], "qty": it.qty, "photo": img[0] if img else ""})
        if not groups:
            raise HTTPException(409, skipped[0]["reason"] if skipped else "Buyurtma uchun mahsulot yo'q")
        base = public_url()
        who = f"@{user['username']}" if user["username"] else f'<a href="tg://user?id={user["telegram_id"]}">{html.escape(user["name"])}</a>'
        out = []
        for g in groups.values():
            n = sum(i["qty"] for i in g["items"])
            total = sum(max(i["price"], 0) * i["qty"] for i in g["items"])
            lines, plain = [], []
            for k, i in enumerate(g["items"], 1):
                price = f"{money(i['price'])} so'm" if i["price"] > 0 else "narxi kelishiladi"
                link = f"{base}/#/listing/{i['id']}" if base else ""
                sub = f"{i['qty']} dona × {price}" + (f" = {money(i['price'] * i['qty'])} so'm" if i["price"] > 0 and i["qty"] > 1 else "")
                lines.append(f"{k}. <b>{html.escape(i['title'])}</b>\n    {sub}" + (f"\n    {link}" if link else ""))
                plain.append(f"{k}) {i['title']}: {sub}" + (f" {link}" if link else ""))
            tail = f"\n<b>Jami: {n} dona" + (f", {money(total)} so'm" if total else "") + "</b>"
            tail_plain = f"\nJami: {n} dona" + (f", {money(total)} so'm" if total else "")
            c.execute("INSERT INTO orders (buyer_id, seller_id, items, total) VALUES (?,?,?,?)",
                      (user["id"], g["seller_id"], json.dumps([{k: v for k, v in i.items() if k != "photo"} for i in g["items"]]), total))
            for i in g["items"]:
                c.execute("INSERT OR IGNORE INTO leads (listing_id, buyer_id) VALUES (?,?)", (i["id"], user["id"]))
                c.execute("DELETE FROM cart WHERE user_id=? AND listing_id=?", (user["id"], i["id"]))   # buyurtma berilgan mahsulot savatdan chiqadi
            notify(c, g["seller_id"], "lead", f"{user['name']} buyurtma berdi", f"{len(g['items'])} ta mahsulot, {n} dona" + (f", {money(total)} so'm" if total else ""), f"#/listing/{g['items'][0]['id']}")
            photos = [i["photo"] for i in g["items"] if i["photo"]]
            seller_text = (f"🛒 <b>Yangi buyurtma</b>\n👤 <b>{html.escape(user['name'])}</b> ({who})\n\n" + "\n".join(lines) + tail
                           + "\n\nNarx, to'lov va yetkazib berishni u bilan Telegramda kelishib oling.")
            tme = f"https://t.me/{g['username']}?text=" + quote(
                "Salom! Buyurtma bermoqchiman:\n" + "\n".join(plain) + tail_plain)
            buyer_text = (f"✅ <b>Buyurtmangiz yuborildi</b>\n🏪 Sotuvchi: <b>{html.escape(g['name'])}</b> (@{g['username']})\n\n" + "\n".join(lines) + tail
                          + "\n\nEndi sotuvchiga Telegramda yozing: narx va yetkazib berishni kelishib oling.")
            tasks.add_task(tg_order_msg, g["tg"], seller_text, photos)
            tasks.add_task(tg_order_msg, user["telegram_id"], buyer_text, photos,
                           {"inline_keyboard": [[{"text": f"✍️ {g['name']} ga yozish", "url": tme}]]})
            out.append({"seller_id": g["seller_id"], "seller_name": g["name"], "username": g["username"], "tme": tme,
                        "count": len(g["items"]), "qty": n, "total": total,
                        "items": [{"id": i["id"], "title": i["title"], "qty": i["qty"], "price": i["price"]} for i in g["items"]]})
    return {"orders": out, "skipped": skipped, "removed": [i["id"] for g in groups.values() for i in g["items"]]}


# ---------- sevimlilar ----------
@app.get("/api/me/favorites")
def my_favorites(user=Depends(current_user)):
    with get_conn() as c:
        rows = c.execute(LISTING_SELECT + " JOIN favorites f ON f.listing_id=l.id WHERE f.user_id=? AND l.status NOT IN ('hidden','expired') ORDER BY l.id DESC", (user["id"],)).fetchall()
        return with_media(c, rows)


@app.put("/api/favorites/{lid}")
def add_favorite(lid: int, user=Depends(current_user)):
    with get_conn() as c:
        if not c.execute("SELECT 1 FROM listings WHERE id=?", (lid,)).fetchone():
            raise HTTPException(404, "E'lon topilmadi")
        c.execute("INSERT OR IGNORE INTO favorites VALUES (?,?)", (user["id"], lid))
    return {"ok": True}


@app.delete("/api/favorites/{lid}")
def remove_favorite(lid: int, user=Depends(current_user)):
    with get_conn() as c:
        c.execute("DELETE FROM favorites WHERE user_id=? AND listing_id=?", (user["id"], lid))
    return {"ok": True}



# ---------- shikoyatlar va moderatsiya ----------
REASONS = {
    "scam": "Aldov yoki firibgarlik",
    "fake_price": "Narx haqiqiy emas (qiziqtirish uchun past narx)",
    "sold": "Allaqachon sotilgan",
    "wrong": "Noto'g'ri toifa yoki ma'lumot",
    "prohibited": "Taqiqlangan mahsulot",
    "other": "Boshqa sabab",
}
MAX_REPORTS_PER_DAY = 20


class ReportIn(BaseModel):
    reason: Literal["scam", "fake_price", "sold", "wrong", "prohibited", "other"]
    note: str = Field(default="", max_length=300)


async def notify_admins(text: str) -> None:
    for aid in admin_ids():
        await tg_send(aid, text)


@app.post("/api/listings/{lid}/report", status_code=201)
def report_listing(lid: int, body: ReportIn, tasks: BackgroundTasks, user=Depends(current_user)):
    with get_conn() as c:
        row = c.execute("SELECT l.id, l.title, l.status, l.user_id, u.telegram_id AS seller_tg FROM listings l JOIN users u ON u.id=l.user_id WHERE l.id=?", (lid,)).fetchone()
        if not row or row["status"] in ("hidden", "expired"):
            raise HTTPException(404, "E'lon topilmadi")
        if row["user_id"] == user["id"]:
            raise HTTPException(400, "O'z e'loningizga shikoyat qilib bo'lmaydi")
        if c.execute("SELECT COUNT(*) FROM reports WHERE reporter_id=? AND created_at >= datetime('now','-1 day')", (user["id"],)).fetchone()[0] >= MAX_REPORTS_PER_DAY:
            raise HTTPException(429, "Bugun juda ko'p shikoyat yubordingiz")
        cur = c.execute("INSERT OR IGNORE INTO reports (listing_id, reporter_id, reason, note) VALUES (?,?,?,?)",
                        (lid, user["id"], body.reason, body.note.strip()))
        if cur.rowcount == 0:
            raise HTTPException(409, "Siz bu e'longa allaqachon shikoyat qilgansiz")
        n = c.execute("SELECT COUNT(*) FROM reports WHERE listing_id=? AND status='open'", (lid,)).fetchone()[0]
        hidden = False
        thr = autohide_threshold()
        if thr and n >= thr and row["status"] == "active":
            c.execute("UPDATE listings SET status='hidden' WHERE id=?", (lid,))
            hidden = True
            notify(c, row["user_id"], "moderation", "E'lon tekshiruvga olindi", f"«{row['title']}» shikoyatlar sababli vaqtincha yashirildi.", "#/my/inactive")
    link = f"{public_url()}/#/admin" if public_url() else ""
    tasks.add_task(notify_admins, f"🚩 Shikoyat: «{html.escape(row['title'])}» (№{lid}), sabab: {REASONS[body.reason]}. "
                   f"Jami {n} ta shikoyat." + (" E'lon avtomatik yashirildi." if hidden else "") + (f"\n{link}" if link else ""))
    if hidden:
        tasks.add_task(tg_send, row["seller_tg"], f"⚠️ «{html.escape(row['title'])}» e'loningiz bir nechta shikoyat sababli tekshiruv uchun vaqtincha yashirildi. "
                       "Moderator ko'rib chiqadi.")
    return {"ok": True, "hidden": hidden}


def require_admin(user=Depends(current_user)):
    if not user["is_admin"]:
        raise HTTPException(403, "Faqat moderatorlar uchun")
    return user


@app.get("/api/admin/queue")
def admin_queue(_=Depends(require_admin)):
    with get_conn() as c:
        listings = c.execute(
            """SELECT l.id, l.title, l.price, l.status, l.city, u.id AS seller_id, u.username AS seller_username,
                      u.first_name AS seller_name, u.banned AS seller_banned, COUNT(*) AS n
               FROM reports r JOIN listings l ON l.id=r.listing_id JOIN users u ON u.id=l.user_id
               WHERE r.status='open' GROUP BY l.id ORDER BY n DESC, MAX(r.created_at) DESC LIMIT 100""").fetchall()
        open_items = []
        for l in listings:
            rs = c.execute("""SELECT r.reason, r.note, r.created_at, u.username AS reporter FROM reports r JOIN users u ON u.id=r.reporter_id
                              WHERE r.listing_id=? AND r.status='open' ORDER BY r.id""", (l["id"],)).fetchall()
            open_items.append({**dict(l), "reports": [{**dict(x), "reason_label": REASONS.get(x["reason"], x["reason"])} for x in rs]})
        hidden = c.execute(
            """SELECT l.id, l.title, l.price, l.city, u.username AS seller_username, u.first_name AS seller_name, u.banned AS seller_banned
               FROM listings l JOIN users u ON u.id=l.user_id
               WHERE l.status='hidden' AND l.id NOT IN (SELECT listing_id FROM reports WHERE status='open')
               ORDER BY l.id DESC LIMIT 50""").fetchall()
        banned = c.execute("""SELECT u.id, u.first_name AS name, u.username,
                                     (SELECT COUNT(*) FROM listings WHERE user_id=u.id AND status='hidden') AS hidden_n
                              FROM users u WHERE u.banned=1 ORDER BY u.id DESC LIMIT 50""").fetchall()
    return {"open": open_items, "hidden": [dict(h) for h in hidden], "banned": [dict(b) for b in banned]}


@app.post("/api/admin/users/{uid}/unban")
def unban(uid: int, tasks: BackgroundTasks, _=Depends(require_admin)):
    """Foydalanuvchi qaytadan kira oladi. E'lonlari yashirilgan holda qoladi: moderator ularni ko'rib, bittalab qaytaradi."""
    with get_conn() as c:
        row = c.execute("SELECT telegram_id, banned FROM users WHERE id=?", (uid,)).fetchone()
        if not row:
            raise HTTPException(404, "Foydalanuvchi topilmadi")
        if not row["banned"]:
            raise HTTPException(409, "Foydalanuvchi bloklanmagan")
        c.execute("UPDATE users SET banned=0 WHERE id=?", (uid,))
    tasks.add_task(tg_send, row["telegram_id"], "✅ Akkauntingiz qayta tiklandi. E'lonlaringiz moderator ko'rib chiqquncha yashirin turadi.")
    return {"ok": True}


class ModerateIn(BaseModel):
    action: Literal["hide", "ok", "ban"]


@app.post("/api/admin/listings/{lid}/moderate")
def moderate(lid: int, body: ModerateIn, tasks: BackgroundTasks, admin=Depends(require_admin)):
    """hide: e'lonni yashirish · ok: muammo yo'q (yashirilgan bo'lsa qaytariladi) · ban: sotuvchini bloklash."""
    with get_conn() as c:
        row = c.execute("""SELECT l.id, l.title, l.status, u.id AS seller_id, u.telegram_id AS seller_tg
                           FROM listings l JOIN users u ON u.id=l.user_id WHERE l.id=?""", (lid,)).fetchone()
        if not row:
            raise HTTPException(404, "E'lon topilmadi")
        if body.action == "ok":
            c.execute("UPDATE reports SET status='resolved', resolution='dismissed' WHERE listing_id=? AND status='open'", (lid,))
            if row["status"] == "hidden":
                c.execute("UPDATE listings SET status='active' WHERE id=?", (lid,))
                tasks.add_task(tg_send, row["seller_tg"], f"✅ «{html.escape(row['title'])}» e'loningiz tekshirildi va qayta ko'rsatilmoqda.")
        elif body.action == "hide":
            c.execute("UPDATE listings SET status='hidden' WHERE id=?", (lid,))
            c.execute("UPDATE reports SET status='resolved', resolution='hidden' WHERE listing_id=? AND status='open'", (lid,))
            tasks.add_task(tg_send, row["seller_tg"], f"⛔ «{html.escape(row['title'])}» e'loningiz qoidalarga mos kelmagani uchun yashirildi.")
        else:  # ban
            if row["seller_tg"] in admin_ids():
                raise HTTPException(400, "Moderatorni bloklab bo'lmaydi")
            c.execute("UPDATE users SET banned=1 WHERE id=?", (row["seller_id"],))
            c.execute("UPDATE listings SET status='hidden' WHERE user_id=?", (row["seller_id"],))
            c.execute("DELETE FROM sessions WHERE user_id=?", (row["seller_id"],))
            c.execute("""UPDATE reports SET status='resolved', resolution='banned'
                         WHERE status='open' AND listing_id IN (SELECT id FROM listings WHERE user_id=?)""", (row["seller_id"],))
            tasks.add_task(tg_send, row["seller_tg"], "⛔ Akkauntingiz qoidalarni buzgani uchun bloklandi. Barcha e'lonlaringiz yashirildi.")
    return {"ok": True}

# ---------- TOP va balans ----------
class TopIn(BaseModel):
    days: int = Field(ge=TOP_MIN_DAYS, le=TOP_MAX_DAYS)


@app.post("/api/listings/{lid}/top")
def promote(lid: int, body: TopIn, user=Depends(current_user)):
    """Balansdan pul yechib e'lonni 3–7 kunga TOPga chiqaradi (yangi tartibida eng tepada, «TOP» belgisi bilan)."""
    cost = top_price() * body.days
    with get_conn() as c:
        own_listing(c, lid, user)
        row = c.execute("SELECT status, COALESCE(top_until > datetime('now'), 0) AS on_top FROM listings WHERE id=?", (lid,)).fetchone()
        if row["status"] != "active":
            raise HTTPException(409, "Faqat faol e'lonni TOPga chiqarish mumkin")
        if row["on_top"]:
            raise HTTPException(409, "E'lon allaqachon TOPda")
        # balans va yechish bitta amalda: parallel so'rovlarda ham manfiyga tushmaydi
        cur = c.execute("UPDATE users SET balance = balance - ? WHERE id=? AND balance >= ?", (cost, user["id"], cost))
        if cur.rowcount != 1:
            have = c.execute("SELECT balance FROM users WHERE id=?", (user["id"],)).fetchone()[0]
            raise HTTPException(402, f"Balans yetarli emas: kerak {cost} so'm, sizda {have} so'm")
        c.execute("UPDATE listings SET top_until = datetime('now', ?) WHERE id=?", (f"+{body.days} days", lid))
        c.execute("INSERT INTO transactions (user_id, amount, kind, listing_id, note) VALUES (?,?,?,?,?)",
                  (user["id"], -cost, "top", lid, f"TOP {body.days} kun"))
        bal = c.execute("SELECT balance FROM users WHERE id=?", (user["id"],)).fetchone()[0]
        until = c.execute("SELECT top_until FROM listings WHERE id=?", (lid,)).fetchone()[0]
    return {"ok": True, "cost": cost, "balance": bal, "top_until": until}


class BotIdIn(BaseModel):
    id: int


@app.post("/api/bot/balance")
def bot_balance(body: BotIdIn, x_bot_secret: str = Header("")):
    """Bot uchun: «Mening balansim». Faqat bot siri bilan; foydalanuvchi yaratilmaydi."""
    if not bot_secret() or not hmac.compare_digest(x_bot_secret, bot_secret()):
        raise HTTPException(403, "Ruxsat yo'q")
    with get_conn() as c:
        u = c.execute("SELECT id, balance, banned FROM users WHERE telegram_id=?", (body.id,)).fetchone()
        if not u:
            return {"registered": False}
        if u["banned"]:
            return {"registered": True, "banned": True}
        tx = c.execute("SELECT amount, note, created_at FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT 5", (u["id"],)).fetchall()
        tops = c.execute("""SELECT id, title, top_until FROM listings WHERE user_id=? AND status='active' AND top_until > datetime('now')
                            ORDER BY top_until""", (u["id"],)).fetchall()
    return {"registered": True, "banned": False, "balance": u["balance"], "price_per_day": top_price(),
            "transactions": [dict(t) for t in tx], "top": [dict(t) for t in tops]}


@app.post("/api/bot/safety")
def bot_safety(body: BotIdIn, x_bot_secret: str = Header("")):
    """Bot uchun: foydalanuvchi ogohlantirishni tasdiqlaganmi. Noma'lum foydalanuvchi tasdiqlamagan hisoblanadi; foydalanuvchi yaratilmaydi."""
    if not bot_secret() or not hmac.compare_digest(x_bot_secret, bot_secret()):
        raise HTTPException(403, "Ruxsat yo'q")
    with get_conn() as c:
        u = c.execute("SELECT safety_ack FROM users WHERE telegram_id=?", (body.id,)).fetchone()
    return {"acked": bool(u and u["safety_ack"])}


@app.post("/api/bot/safety/ack")
def bot_safety_ack(tg: BotUser, x_bot_secret: str = Header("")):
    """Foydalanuvchi botda «Tushundim» tugmasini bosdi: tasdiq saqlanadi (kerak bo'lsa akkaunt yaratiladi)."""
    if not bot_secret() or not hmac.compare_digest(x_bot_secret, bot_secret()):
        raise HTTPException(403, "Ruxsat yo'q")
    with get_conn() as c:
        uid = upsert_user(c, tg.model_dump())
        c.execute("UPDATE users SET safety_ack=1 WHERE id=?", (uid,))
    return {"ok": True}


class BotRateIn(BaseModel):
    id: int
    seller_id: int
    rating: int = Field(ge=1, le=5)


@app.post("/api/bot/rate")
def bot_rate(body: BotRateIn, x_bot_secret: str = Header("")):
    """Bot uchun: xaridor Telegramdagi yulduz tugmasini bosganda baho saqlanadi (faqat sotuvchi bilan bog'langan xaridor)."""
    if not bot_secret() or not hmac.compare_digest(x_bot_secret, bot_secret()):
        raise HTTPException(403, "Ruxsat yo'q")
    with get_conn() as c:
        u = c.execute("SELECT id, banned FROM users WHERE telegram_id=?", (body.id,)).fetchone()
        if not u or u["banned"] or u["id"] == body.seller_id:
            raise HTTPException(403, "Baholash mumkin emas")
        if not c.execute("SELECT 1 FROM users WHERE id=? AND banned=0", (body.seller_id,)).fetchone():
            raise HTTPException(404, "Sotuvchi topilmadi")
        if not c.execute("""SELECT 1 FROM leads t JOIN listings l ON l.id=t.listing_id WHERE t.buyer_id=? AND l.user_id=? LIMIT 1""",
                         (u["id"], body.seller_id)).fetchone():
            raise HTTPException(403, "Avval sotuvchiga yozgan bo'lishingiz kerak")
        c.execute("""INSERT INTO reviews (seller_id, buyer_id, rating) VALUES (?,?,?)
                     ON CONFLICT(seller_id, buyer_id) DO UPDATE SET rating=excluded.rating, created_at=CURRENT_TIMESTAMP""",
                  (body.seller_id, u["id"], body.rating))
        rt = seller_rating(c, body.seller_id)
        notify(c, body.seller_id, "rating", f"Yangi baho: {body.rating} ★", "Xaridor sizni baholadi", f"#/seller/{body.seller_id}")
    return {"ok": True, **rt}


@app.get("/api/me/transactions")
def my_transactions(user=Depends(current_user)):
    with get_conn() as c:
        rows = c.execute("SELECT id, amount, kind, listing_id, note, created_at FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
    return [dict(r) for r in rows]


class TopupIn(BaseModel):
    amount: int = Field(gt=0, le=100_000_000)
    note: str = Field(default="", max_length=200)


@app.post("/api/admin/users/{uid}/topup")
def topup(uid: int, body: TopupIn, tasks: BackgroundTasks, admin=Depends(require_admin)):
    """Balansni to'ldirish. To'lov provayderi (Payme/Click) ulangunga qadar admin to'lovni tekshirib qo'lda kiritadi."""
    with get_conn() as c:
        row = c.execute("SELECT telegram_id FROM users WHERE id=?", (uid,)).fetchone()
        if not row:
            raise HTTPException(404, "Foydalanuvchi topilmadi")
        c.execute("UPDATE users SET balance = balance + ? WHERE id=?", (body.amount, uid))
        c.execute("INSERT INTO transactions (user_id, amount, kind, note) VALUES (?,?,?,?)",
                  (uid, body.amount, "topup", f"{body.note} (admin #{admin['id']})".strip()))
        bal = c.execute("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()[0]
        notify(c, uid, "balance", "Balans to'ldirildi", f"+{body.amount:,} so'm. Hozir: {bal:,} so'm.".replace(",", " "), "#/my/balance")
    tasks.add_task(tg_send, row["telegram_id"], f"💳 Balansingiz {body.amount:,} so'mga to'ldirildi. Hozir: {bal:,} so'm.".replace(",", " "))
    return {"ok": True, "balance": bal}


def topup_rows(c, uid: int, limit: int = 5) -> list[dict]:
    """Foydalanuvchining oxirgi to'ldirishlari va har biridan qancha summa hali qaytarilmagani."""
    out = []
    for t in c.execute("SELECT id, amount, note, created_at FROM transactions WHERE user_id=? AND kind='topup' ORDER BY id DESC LIMIT ?", (uid, limit)):
        back = c.execute("SELECT COALESCE(-SUM(amount),0) FROM transactions WHERE ref_id=? AND kind='reversal'", (t["id"],)).fetchone()[0]
        out.append({"id": t["id"], "amount": t["amount"], "note": t["note"], "created_at": t["created_at"], "left": t["amount"] - back})
    return out


class ReverseIn(BaseModel):
    amount: Optional[int] = Field(default=None, gt=0, le=100_000_000)   # bo'sh = qolgan hammasi
    note: str = Field(default="", max_length=200)


@app.post("/api/admin/transactions/{tid}/reverse")
def reverse_topup(tid: int, body: ReverseIn, tasks: BackgroundTasks, admin=Depends(require_admin)):
    """Xato kiritilgan to'ldirishni (masalan, ortiqcha nol) to'liq yoki qisman qaytarish. Yozuv o'chirilmaydi: hisob tarixiga minus yozuv qo'shiladi."""
    with get_conn() as c:
        t = c.execute("SELECT t.id, t.user_id, t.amount, t.kind, u.telegram_id, u.balance FROM transactions t JOIN users u ON u.id=t.user_id WHERE t.id=?", (tid,)).fetchone()
        if not t or t["kind"] != "topup":
            raise HTTPException(404, "To'ldirish topilmadi")
        left = next(x["left"] for x in topup_rows(c, t["user_id"], 10_000) if x["id"] == tid)
        amt = body.amount or left
        if left <= 0:
            raise HTTPException(409, "Bu to'ldirish allaqachon to'liq qaytarilgan")
        if amt > left:
            raise HTTPException(422, f"Ko'pi bilan {left:,} so'm qaytarish mumkin".replace(",", " "))
        if t["balance"] < amt:
            raise HTTPException(409, "Foydalanuvchi bu pulning bir qismini sarflab bo'lgan, balans yetarli emas")
        c.execute("UPDATE users SET balance = balance - ? WHERE id=?", (amt, t["user_id"]))
        c.execute("INSERT INTO transactions (user_id, amount, kind, note, ref_id) VALUES (?,?,?,?,?)",
                  (t["user_id"], -amt, "reversal", f"Tuzatish: {body.note or 'xato kiritilgan summa'} (admin #{admin['id']})", tid))
        bal = c.execute("SELECT balance FROM users WHERE id=?", (t["user_id"],)).fetchone()[0]
        notify(c, t["user_id"], "balance", "Balans tuzatildi", f"-{amt:,} so'm (xato kiritilgan summa). Hozir: {bal:,} so'm.".replace(",", " "), "#/my/balance")
    tasks.add_task(tg_send, t["telegram_id"], f"🔧 Balans tuzatildi: xato kiritilgan {amt:,} so'm qaytarib olindi. Hozir: {bal:,} so'm.".replace(",", " "))
    return {"ok": True, "balance": bal, "left": left - amt}


class AnnounceIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(default="", max_length=300)
    link: str = Field(default="", max_length=120)


@app.post("/api/admin/announce")
def announce(body: AnnounceIn, admin=Depends(require_admin)):
    """Moderator hamma foydalanuvchilarga saytdan xabar yuboradi (qo'ng'iroqcha orqali)."""
    link = body.link.strip()
    if link and not link.startswith("#/"):
        raise HTTPException(422, "Havola «#/» bilan boshlanishi kerak")
    with get_conn() as c:
        ids = [r[0] for r in c.execute("SELECT id FROM users WHERE banned=0")]
        for uid in ids:
            notify(c, uid, "announce", body.title.strip(), body.body.strip(), link)
    return {"ok": True, "sent": len(ids)}


@app.get("/api/admin/feedback")
def admin_feedback(status: Literal["new", "done", "all"] = "new", admin=Depends(require_admin)):
    q = """SELECT f.id, f.kind, f.text, f.status, f.reply, f.created_at, u.id AS user_id, u.username, u.first_name
           FROM feedback f JOIN users u ON u.id=f.user_id"""
    args: list = []
    if status != "all":
        q += " WHERE f.status=?"
        args.append(status)
    with get_conn() as c:
        rows = c.execute(q + " ORDER BY f.id DESC LIMIT 100", args).fetchall()
        counts = {r[0]: r[1] for r in c.execute("SELECT status, COUNT(*) FROM feedback GROUP BY status")}
    return {"items": [dict(r) for r in rows], "new": counts.get("new", 0), "done": counts.get("done", 0)}


class FeedbackReply(BaseModel):
    reply: str = Field(default="", max_length=1000)
    done: bool = True


@app.post("/api/admin/feedback/{fid}/reply")
def reply_feedback(fid: int, body: FeedbackReply, tasks: BackgroundTasks, admin=Depends(require_admin)):
    with get_conn() as c:
        row = c.execute("SELECT f.user_id, f.text, u.telegram_id FROM feedback f JOIN users u ON u.id=f.user_id WHERE f.id=?", (fid,)).fetchone()
        if not row:
            raise HTTPException(404, "Murojaat topilmadi")
        reply = body.reply.strip()
        c.execute("UPDATE feedback SET reply=?, status=?, replied_at=datetime('now') WHERE id=?", (reply, "done" if body.done else "new", fid))
        if reply:
            notify(c, row["user_id"], "feedback", "Murojaatingizga javob keldi", reply[:200], "#/feedback")
    if reply:
        tasks.add_task(tg_send, row["telegram_id"], f"💬 <b>Murojaatingizga javob:</b>\n{html.escape(reply)}")
    return {"ok": True}


@app.get("/api/admin/users")
def admin_find_user(q: str = Query(..., min_length=1, max_length=64), _=Depends(require_admin)):
    """Ism, familiya, @username (pastki chiziq bilan ham), Telegram ID sayt ID, tashkilot, rahbar, STIR yoki telefon bo'yicha qidiradi (katta-kichik harf farqsiz)."""
    needle = q.strip().lstrip("@").casefold()
    digits = re.sub(r"\D", "", needle)
    with get_conn() as c:
        rows = c.execute("""SELECT u.id, u.telegram_id, u.first_name, u.last_name, u.username, u.balance, u.verified,
                                   COALESCE(v.org_name || ' ' || v.owner_name, '') AS org, COALESCE(v.inn, '') AS inn, COALESCE(v.phone, '') AS phone
                            FROM users u LEFT JOIN verifications v ON v.user_id=u.id ORDER BY u.id DESC""").fetchall()
    out = []
    for r in rows:
        full = f"{r['first_name']} {r['last_name']}".strip()
        hay = (full + " " + (r["username"] or "") + " " + r["org"]).casefold()
        if needle in hay or needle == str(r["telegram_id"]) or needle == f"#{r['id']}" or (len(digits) >= 7 and (digits == r["inn"] or r["phone"].endswith(digits))):
            out.append({"id": r["id"], "name": full or r["username"] or "Foydalanuvchi", "username": r["username"], "balance": r["balance"], "verified": bool(r["verified"])})
            if len(out) >= 10:
                break
    with get_conn() as c:
        for u in out:
            u["topups"] = topup_rows(c, u["id"])
    return out


class VerifyIn(BaseModel):
    value: bool = True


# ---------- sotuvchi hujjatlari (YTT / MCHJ): faqat moderatorlar ----------
MAX_DOCS = 10
MAX_DOC_BYTES = 10 * 1024 * 1024
DOC_LINK_TTL = 15 * 60
_doc_key = secrets.token_bytes(32)   # hujjat havolalari imzosi: server qayta ishga tushsa eskilari bekor bo'ladi
DOC_MIME = {".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".pdf": "application/pdf"}


def _doc_sig(did: int, exp: int) -> str:
    return hmac.new(_doc_key, f"{did}:{exp}".encode(), hashlib.sha256).hexdigest()


def ver_row(c, uid: int) -> dict:
    r = c.execute("SELECT * FROM verifications WHERE user_id=?", (uid,)).fetchone()
    return dict(r) if r else {"user_id": uid, "kind": "", "org_name": "", "owner_name": "", "inn": "", "note": "", "phone": "", "phone_at": None,
                              "owner_ok": 0, "phone_ok": 0, "asked_at": None, "checked_by": "", "checked_at": None}


def ver_missing(v: dict, ndocs: int) -> list[str]:
    """Galochka berish uchun yetishmayotgan narsalar (bo'sh ro'yxat = hammasi joyida)."""
    out = []
    if not v["kind"]: out.append("YTT yoki MCHJ tanlanmagan")
    if not v["owner_name"]: out.append("Rahbar F.I.Sh. yozilmagan")
    if not ndocs: out.append("Hujjat yuklanmagan")
    if not v["phone"]: out.append("Telegram telefon raqami olinmagan")
    if not v["owner_ok"]: out.append("Hujjat tekshirilgani belgilanmagan")
    if not v["phone_ok"]: out.append("Raqam rahbarga tegishli ekani belgilanmagan")
    return out


def ver_state(c, uid: int) -> dict:
    u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        raise HTTPException(404, "Foydalanuvchi topilmadi")
    v = ver_row(c, uid)
    docs = c.execute("SELECT * FROM verify_docs WHERE user_id=? ORDER BY id", (uid,)).fetchall()
    exp = int(time.time()) + DOC_LINK_TTL
    return {"id": uid, "name": public_user(u)["name"], "username": u["username"], "telegram_id": u["telegram_id"], "banned": bool(u["banned"]),
            "verified": bool(u["verified"]), "info": v, "missing": ver_missing(v, len(docs)),
            "docs": [{"id": d["id"], "name": d["orig_name"], "size": d["size"], "pdf": d["filename"].endswith(".pdf"), "by": d["uploaded_by"], "created_at": d["created_at"],
                      "url": f"/api/admin/docs/{d['id']}/file?e={exp}&s={_doc_sig(d['id'], exp)}"} for d in docs]}


def _mod_name(admin: dict) -> str:
    return ("@" + admin["username"]) if admin["username"] else admin["name"]


class VerInfoIn(BaseModel):
    kind: Literal["", "ytt", "mchj"] = ""
    org_name: str = Field(default="", max_length=150)
    owner_name: str = Field(default="", max_length=120)
    inn: str = Field(default="", max_length=20)
    note: str = Field(default="", max_length=500)
    owner_ok: bool = False
    phone_ok: bool = False


@app.get("/api/admin/sellers/{uid}/docs")
def admin_docs(uid: int, _=Depends(require_admin)):
    with get_conn() as c:
        return ver_state(c, uid)


@app.put("/api/admin/sellers/{uid}/docs")
def admin_docs_save(uid: int, body: VerInfoIn, admin=Depends(require_admin)):
    inn = re.sub(r"\D", "", body.inn)
    if body.inn.strip() and len(inn) not in (9, 14):
        raise HTTPException(422, "STIR 9 ta, JSHSHIR 14 ta raqamdan iborat bo'ladi")
    with get_conn() as c:
        old = ver_state(c, uid)
        if body.phone_ok and not old["info"]["phone"]:
            raise HTTPException(422, "Avval sotuvchidan Telegram telefon raqamini so'rang")
        v = {**old["info"], "kind": body.kind, "org_name": body.org_name.strip(), "owner_name": body.owner_name.strip(), "inn": inn, "note": body.note.strip(),
             "owner_ok": int(body.owner_ok), "phone_ok": int(body.phone_ok)}
        if old["verified"] and not old["missing"] and ver_missing(v, len(old["docs"])):
            raise HTTPException(409, "Sotuvchida galochka bor. Avval galochkani olib tashlang")
        c.execute("INSERT OR IGNORE INTO verifications (user_id) VALUES (?)", (uid,))
        c.execute("""UPDATE verifications SET kind=?, org_name=?, owner_name=?, inn=?, note=?, owner_ok=?, phone_ok=?, checked_by=?, checked_at=CURRENT_TIMESTAMP
                     WHERE user_id=?""", (v["kind"], v["org_name"], v["owner_name"], v["inn"], v["note"], v["owner_ok"], v["phone_ok"], _mod_name(admin), uid))
        return ver_state(c, uid)


@app.post("/api/admin/sellers/{uid}/docs", status_code=201)
async def admin_doc_upload(uid: int, file: UploadFile, admin=Depends(require_admin)):
    data = await file.read(MAX_DOC_BYTES + 1)
    if len(data) > MAX_DOC_BYTES:
        raise HTTPException(413, "Hujjat hajmi 10 MB dan oshmasin")
    ext = ".pdf" if data[:5] == b"%PDF-" else sniff_image(data)
    if not ext:
        raise HTTPException(415, "Faqat PDF, JPG, PNG yoki WEBP")
    with get_conn() as c:
        if len(ver_state(c, uid)["docs"]) >= MAX_DOCS:
            raise HTTPException(422, f"Eng ko'pi bilan {MAX_DOCS} ta hujjat")
        name = secrets.token_hex(16) + ext
        path = DOCS_DIR / name
        path.write_bytes(data)
        path.chmod(0o600)
        orig = re.sub(r"[\x00-\x1f/\\\\]", " ", file.filename or "").strip()[-80:] or ("hujjat" + ext)
        c.execute("INSERT INTO verify_docs (user_id, filename, orig_name, size, uploaded_by) VALUES (?,?,?,?,?)", (uid, name, orig, len(data), _mod_name(admin)))
        return ver_state(c, uid)


@app.delete("/api/admin/docs/{did}")
def admin_doc_delete(did: int, _=Depends(require_admin)):
    with get_conn() as c:
        d = c.execute("SELECT * FROM verify_docs WHERE id=?", (did,)).fetchone()
        if not d:
            raise HTTPException(404, "Hujjat topilmadi")
        s = ver_state(c, d["user_id"])
        if s["verified"] and not s["missing"] and len(s["docs"]) == 1:
            raise HTTPException(409, "Sotuvchida galochka bor. Avval galochkani olib tashlang")
        c.execute("DELETE FROM verify_docs WHERE id=?", (did,))
        res = ver_state(c, d["user_id"])
    (DOCS_DIR / d["filename"]).unlink(missing_ok=True)
    return res


@app.get("/api/admin/docs/{did}/file")
def admin_doc_file(did: int, e: int = 0, s: str = ""):
    """Hujjat fayli. Havolani faqat moderator oladi (imzoli, 15 daqiqa amal qiladi), shuning uchun PDF tashqi brauzerda ham ochiladi."""
    if e < time.time() or not hmac.compare_digest(s.encode(), _doc_sig(did, e).encode()):
        raise HTTPException(403, "Havola eskirgan. Sotuvchi sahifasini yangilab, qaytadan oching")
    with get_conn() as c:
        d = c.execute("SELECT * FROM verify_docs WHERE id=?", (did,)).fetchone()
    path = DOCS_DIR / d["filename"] if d else None
    if not path or not path.is_file():
        raise HTTPException(404, "Hujjat topilmadi")
    return FileResponse(path, media_type=DOC_MIME[path.suffix], filename=d["orig_name"], content_disposition_type="inline",
                        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex"})


@app.post("/api/admin/sellers/{uid}/ask-docs")
async def admin_ask_docs(uid: int, admin=Depends(require_admin)):
    """Sotuvchiga botdan so'rov: hujjatni moderatorga yuborish va Telegram raqamini tugma orqali ulashish."""
    if not admin["username"]:
        raise HTTPException(422, "Sizda Telegram username yo'q: sotuvchi hujjatni kimga yuborishni bilmaydi")
    with get_conn() as c:
        s = ver_state(c, uid)
    mod, site = "@" + html.escape(admin["username"]), html.escape(site_name())
    text = (f"🔵 <b>{site}: «Tasdiqlangan sotuvchi» belgisi uchun tekshiruv</b>\n\n"
            f"1. YTT yoki MCHJ guvohnomasini (rasm yoki PDF) {mod} ga yuboring.\n"
            "2. Pastdagi «📱 Raqamimni yuborish» tugmasini bosing. Raqam YTT/MCHJ rahbari nomida bo'lishi kerak.\n\n"
            "Hujjat va raqamni faqat moderatorlar ko'radi. Ularni yuborib, tekshiruv uchun saqlanishiga rozilik bildirasiz.\n\n"
            f"———\n<b>Проверка для значка «Проверенный продавец»</b>\n1. Отправьте свидетельство ИП (YTT) или ООО (MCHJ) (фото или PDF) {mod}.\n"
            "2. Нажмите кнопку «📱 Raqamimni yuborish» внизу. Номер должен быть оформлен на руководителя ИП/ООО.\n\n"
            "Документы и номер видят только модераторы. Отправляя их, вы соглашаетесь на их хранение для проверки.")
    kb = {"keyboard": [[{"text": "📱 Raqamimni yuborish", "request_contact": True}]], "resize_keyboard": True, "one_time_keyboard": True}
    if await tg_send(s["telegram_id"], text, kb) is False:
        raise HTTPException(502, "Xabar bormadi: sotuvchi botni ochmagan yoki bloklagan")
    with get_conn() as c:
        c.execute("INSERT OR IGNORE INTO verifications (user_id) VALUES (?)", (uid,))
        c.execute("UPDATE verifications SET asked_at=CURRENT_TIMESTAMP WHERE user_id=?", (uid,))
        return ver_state(c, uid)


@app.get("/api/admin/verified")
def admin_verified(_=Depends(require_admin)):
    """Galochkali va tekshiruvdagi sotuvchilar; hujjati to'liq bo'lmaganlar tepada."""
    with get_conn() as c:
        rows = c.execute("""SELECT u.id, u.verified, u.first_name, u.last_name, u.username FROM users u
                            WHERE u.verified=1 OR u.id IN (SELECT user_id FROM verifications) OR u.id IN (SELECT user_id FROM verify_docs)
                            ORDER BY u.id DESC LIMIT 500""").fetchall()
        out = []
        for u in rows:
            v = ver_row(c, u["id"])
            n = c.execute("SELECT COUNT(*) FROM verify_docs WHERE user_id=?", (u["id"],)).fetchone()[0]
            out.append({"id": u["id"], "name": f"{u['first_name']} {u['last_name']}".strip() or u["username"] or "Foydalanuvchi", "username": u["username"], "verified": bool(u["verified"]),
                        "kind": v["kind"], "org_name": v["org_name"], "docs": n, "complete": not ver_missing(v, n)})
    return sorted(out, key=lambda x: (x["complete"] and x["verified"], not x["verified"]))


class BotPhoneIn(BaseModel):
    id: int
    phone: str = Field(min_length=5, max_length=25)


@app.post("/api/bot/phone")
def bot_phone(body: BotPhoneIn, tasks: BackgroundTasks, x_bot_secret: str = Header("")):
    """Bot uchun: sotuvchi «Raqamimni yuborish» tugmasini bosdi (raqam shu Telegram akkauntniki ekanini bot tekshirgan)."""
    if not bot_secret() or not hmac.compare_digest(x_bot_secret, bot_secret()):
        raise HTTPException(403, "Ruxsat yo'q")
    digits = re.sub(r"\D", "", body.phone)
    if not 7 <= len(digits) <= 15:
        raise HTTPException(422, "Raqam noto'g'ri")
    phone = "+" + digits
    with get_conn() as c:
        u = c.execute("SELECT * FROM users WHERE telegram_id=?", (body.id,)).fetchone()
        v = ver_row(c, u["id"]) if u else None
        if not u or not v["asked_at"]:   # so'ralmagan raqam saqlanmaydi
            return {"ok": False}
        same = v["phone"] == phone
        c.execute("UPDATE verifications SET phone=?, phone_at=CURRENT_TIMESTAMP, phone_ok=? WHERE user_id=?", (phone, v["phone_ok"] if same else 0, u["id"]))
        name = public_user(u)["name"]
    link = f"\n{public_url()}/#/seller/{u['id']}?docs=1" if public_url() else ""
    warn = "\n⚠️ Raqam avvalgisidan boshqa, qayta tekshiring." if v["phone"] and not same else ""
    tasks.add_task(notify_admins, f"📱 {html.escape(name)} tekshiruv uchun telefon raqamini yubordi.{warn}{link}")
    return {"ok": True}


@app.post("/api/admin/users/{uid}/verify")
def admin_verify(uid: int, body: VerifyIn, _=Depends(require_admin)):
    """Galochka berish (YTT/MCHJ hujjati va raqam tekshirilgan bo'lsagina) yoki olib tashlash."""
    with get_conn() as c:
        if not c.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
            raise HTTPException(404, "Foydalanuvchi topilmadi")
        if body.value:
            miss = ver_state(c, uid)["missing"]
            if miss:
                raise HTTPException(422, "Galochka berib bo'lmaydi. " + "; ".join(miss))
        c.execute("UPDATE users SET verified=? WHERE id=?", (1 if body.value else 0, uid))
        if body.value:
            notify(c, uid, "verified", "Akkauntingiz tasdiqlandi", "Profilingiz va e'lonlaringizda tasdiqlangan sotuvchi belgisi ko'rinadi", f"#/seller/{uid}")
    return {"ok": True, "verified": body.value}


# ---------- sotuvchi reytingi ----------
class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=500)


@app.post("/api/sellers/{sid}/review")
def review_seller(sid: int, body: ReviewIn, user=Depends(current_user)):
    with get_conn() as c:
        if not c.execute("SELECT 1 FROM users WHERE id=? AND banned=0", (sid,)).fetchone():
            raise HTTPException(404, "Sotuvchi topilmadi")
        if sid == user["id"]:
            raise HTTPException(400, "O'zingizga baho qo'ya olmaysiz")
        if not review_state(c, user, sid)["can"]:
            raise HTTPException(403, "Baho faqat sotuvchiga yozgan xaridorlar uchun")
        c.execute("""INSERT INTO reviews (seller_id, buyer_id, rating, comment) VALUES (?,?,?,?)
                     ON CONFLICT(seller_id, buyer_id) DO UPDATE SET rating=excluded.rating, comment=excluded.comment, created_at=CURRENT_TIMESTAMP""",
                  (sid, user["id"], body.rating, body.comment.strip()))
        notify(c, sid, "rating", f"Yangi baho: {body.rating} ★", body.comment.strip()[:120] or "Xaridor sizni baholadi", f"#/seller/{sid}")
        return {"ok": True, **seller_rating(c, sid)}


@app.get("/api/sellers/{sid}")
def seller_page(sid: int, viewer=Depends(optional_user)):
    with get_conn() as c:
        u = c.execute("SELECT * FROM users WHERE id=?", (sid,)).fetchone()
        if not u or (u["banned"] and not (viewer and viewer["is_admin"])):   # bloklanganni faqat moderator ko'radi (hujjatlari uchun)
            raise HTTPException(404, "Sotuvchi topilmadi")
        revs = c.execute("""SELECT r.rating, r.comment, r.created_at, b.first_name AS buyer FROM reviews r JOIN users b ON b.id=r.buyer_id
                            WHERE r.seller_id=? ORDER BY r.id DESC LIMIT 50""", (sid,)).fetchall()
        n = c.execute("SELECT COUNT(*) FROM listings WHERE user_id=? AND status='active'", (sid,)).fetchone()[0]
        return {"id": sid, "name": public_user(u)["name"], "avatar": u["avatar"], "banner": u["banner"], "verified": bool(u["verified"]), "created_at": u["created_at"], "active_listings": n,
                **seller_rating(c, sid), **follow_state(c, viewer, sid), "reviews": [dict(r) for r in revs], "review": review_state(c, viewer, sid)}


async def notify_followers(chat_ids: list, seller: str, lid: int, title: str, price: int) -> None:
    link = f"\n{public_url()}/?l={lid}" if public_url() else ""
    cost = f"{price:,} so'm".replace(",", " ") if price else "narx kelishiladi"
    for cid in chat_ids:
        await tg_send(cid, f"🆕 <b>{html.escape(seller)}</b> yangi e'lon qo'ydi:\n«{html.escape(title)}», {cost}{link}")
        await asyncio.sleep(0.05)   # Telegram chegarasidan (sekundiga ~30 xabar) oshmaslik uchun


# ---------- kuzatish (obuna) ----------
@app.put("/api/sellers/{sid}/follow")
def follow(sid: int, user=Depends(current_user)):
    if sid == user["id"]:
        raise HTTPException(400, "O'zingizni kuzata olmaysiz")
    with get_conn() as c:
        if not c.execute("SELECT 1 FROM users WHERE id=? AND banned=0", (sid,)).fetchone():
            raise HTTPException(404, "Sotuvchi topilmadi")
        cur = c.execute("INSERT OR IGNORE INTO follows (follower_id, seller_id) VALUES (?,?)", (user["id"], sid))
        if cur.rowcount == 1:
            notify(c, sid, "follower", f"{user['name']} sizni kuzata boshladi", "", f"#/seller/{user['id']}")
        return follow_state(c, user, sid)


@app.delete("/api/sellers/{sid}/follow")
def unfollow(sid: int, user=Depends(current_user)):
    with get_conn() as c:
        c.execute("DELETE FROM follows WHERE follower_id=? AND seller_id=?", (user["id"], sid))
        return follow_state(c, user, sid)


# ---------- sevimli kategoriyalar ----------
MAX_FAV_CATS = 20


@app.get("/api/me/categories")
def my_fav_categories(user=Depends(current_user)):
    with get_conn() as c:
        return {"slugs": [r[0] for r in c.execute("SELECT c.slug FROM fav_categories f JOIN categories c ON c.id=f.category_id WHERE f.user_id=? ORDER BY c.sort", (user["id"],))]}


@app.put("/api/me/categories/{slug}")
def add_fav_category(slug: str, user=Depends(current_user)):
    with get_conn() as c:
        row = c.execute("SELECT id FROM categories WHERE slug=?", (slug,)).fetchone()
        if not row:
            raise HTTPException(404, "Kategoriya topilmadi")
        if c.execute("SELECT COUNT(*) FROM fav_categories WHERE user_id=?", (user["id"],)).fetchone()[0] >= MAX_FAV_CATS:
            raise HTTPException(409, f"Sevimli kategoriyalar {MAX_FAV_CATS} tadan oshmasin")
        c.execute("INSERT OR IGNORE INTO fav_categories (user_id, category_id) VALUES (?,?)", (user["id"], row[0]))
    return my_fav_categories(user)


@app.delete("/api/me/categories/{slug}")
def remove_fav_category(slug: str, user=Depends(current_user)):
    with get_conn() as c:
        c.execute("DELETE FROM fav_categories WHERE user_id=? AND category_id=(SELECT id FROM categories WHERE slug=?)", (user["id"], slug))
    return my_fav_categories(user)


# ---------- shaxsiy lenta (Instagram uslubida) ----------
FEED_PAGE = 8
FEED_POOL = 400


def _terms(queries: list[str]) -> list[str]:
    out = []
    for q in queries:
        out += [w for w in re.split(r"[^\w]+", q.lower()) if len(w) >= 3]
    return list(dict.fromkeys(out))[:20]


@app.get("/api/feed")
def feed(
    tab: Literal["foryou", "following", "favcats", "recent"] = "foryou",
    page: int = Query(1, ge=1),
    seed: int = Query(0, ge=0, le=1_000_000),
    seen: str = Query("", max_length=400),
    qs: str = Query("", max_length=600),
    viewer=Depends(optional_user),
):
    """Foydalanuvchiga mos e'lonlar. Signallar: kuzatilgan sotuvchilar, sevimli kategoriyalar, sevimli e'lonlar,
    oxirgi ko'rilganlar va qidiruvlar. Kirmagan foydalanuvchi uchun brauzerdagi ko'rilgan/qidiruvlar (seen, qs) ishlatiladi."""
    local_seen = [int(x) for x in re.findall(r"\d+", seen)][:40]
    local_q = [x.strip()[:60] for x in qs.split("|") if x.strip()][:8]
    uid = viewer["id"] if viewer else None
    with get_conn() as c:
        follows, favcat_ids, fav_cats, view_ids, view_cats, queries = set(), set(), set(), list(local_seen), set(), list(local_q)
        if uid:
            follows = {r[0] for r in c.execute("SELECT seller_id FROM follows WHERE follower_id=?", (uid,))}
            for (cid,) in c.execute("SELECT category_id FROM fav_categories WHERE user_id=?", (uid,)).fetchall():
                favcat_ids.add(cid)
                favcat_ids |= {r[0] for r in c.execute("SELECT id FROM categories WHERE parent_id=?", (cid,))}
            fav_cats = {r[0] for r in c.execute("SELECT l.category_id FROM favorites f JOIN listings l ON l.id=f.listing_id WHERE f.user_id=?", (uid,))}
            view_ids = [r[0] for r in c.execute("SELECT listing_id FROM views WHERE user_id=? ORDER BY viewed_at DESC LIMIT 40", (uid,))] + local_seen
            queries = [r[0] for r in c.execute("SELECT q FROM searches WHERE user_id=? ORDER BY id DESC LIMIT 8", (uid,))] + local_q
        if view_ids:
            marks = ",".join("?" * len(view_ids))
            view_cats = {r[0] for r in c.execute(f"SELECT category_id FROM listings WHERE id IN ({marks})", view_ids)}

        if tab in ("following", "favcats") and not uid:
            return {"items": [], "has_more": False, "login_required": True}

        where, args = " WHERE l.status='active'", []
        if uid:
            where += " AND l.user_id <> ?"; args.append(uid)
        if tab == "recent":
            order_ids = list(dict.fromkeys(view_ids))[:40]
            if not order_ids:
                return {"items": [], "has_more": False}
            where += f" AND l.id IN ({','.join('?' * len(order_ids))})"; args += order_ids
        if tab == "following":
            if not follows:
                return {"items": [], "has_more": False, "empty": "no_follows"}
            where += f" AND l.user_id IN ({','.join('?' * len(follows))})"; args += list(follows)
        if tab == "favcats":
            if not favcat_ids:
                return {"items": [], "has_more": False, "empty": "no_favcats"}
            where += f" AND l.category_id IN ({','.join('?' * len(favcat_ids))})"; args += list(favcat_ids)
        rows = [dict(r) for r in c.execute(LISTING_SELECT + where + " ORDER BY l.refreshed_at DESC, l.id DESC LIMIT ?", args + [FEED_POOL])]

        terms = _terms(queries)
        seen_set = set(view_ids)
        for r in rows:
            score, reason = 0.0, "Yangi e'lon"
            age_days = max(0.0, (time.time() - datetime.strptime(r["refreshed_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()) / 86400)
            score += 2.0 * math.exp(-age_days / 10)
            jitter = (((r["id"] * 2654435761) + seed) % 1000) / 1000
            score += jitter * 0.8
            hay = f"{r['title']} {r['brand']}".lower()
            hit = next((t for t in terms if t in hay), None)
            if hit:
                score += 3; reason = f"Siz qidirgan: {hit}"
            if r["category_id"] in view_cats:
                score += 2; reason = "Oxirgi ko'rganingizga o'xshash"
            if r["category_id"] in fav_cats:
                score += 2; reason = "Sevimlilaringizga o'xshash"
            if r["category_id"] in favcat_ids:
                score += 3; reason = "Sevimli kategoriya"
            if r["user_id"] in follows:
                score += 5; reason = "Kuzatayotgan sotuvchingiz"
            if r["is_top"]:
                score += 1.5
            if r["id"] in seen_set and tab == "foryou":
                score -= 3
            r["score"], r["reason"] = score, reason
        if tab == "recent":
            pos = {i: n for n, i in enumerate(order_ids)}
            rows.sort(key=lambda r: pos[r["id"]])
        elif tab == "foryou":
            rows.sort(key=lambda r: -r["score"])
        start = (page - 1) * FEED_PAGE
        chunk = rows[start:start + FEED_PAGE]
        for r in chunk:
            r["images"] = [x[0] for x in c.execute("SELECT filename FROM images WHERE listing_id=? ORDER BY id LIMIT 4", (r["id"],))]
            u = c.execute("SELECT * FROM users WHERE id=?", (r["user_id"],)).fetchone()
            r["seller"] = {"id": r["user_id"], "name": public_user(u)["name"], "verified": public_user(u)["verified"], "following": r["user_id"] in follows,
                           "rating_avg": r.get("seller_avg"), "rating_count": r.get("seller_cnt") or 0}
            r["fav"] = bool(uid) and c.execute("SELECT 1 FROM favorites WHERE user_id=? AND listing_id=?", (uid, r["id"])).fetchone() is not None
            r.pop("score", None)
        return {"items": chunk, "page": page, "has_more": len(rows) > start + FEED_PAGE}


# ---------- statik ----------
@app.get("/")
def index():
    """index.html dagi {{SITE}}/{{BRAND}}/{{TLD}} joylariga sayt nomi qo'yiladi (nomni o'zgartirish uchun faqat SITE_NAME)."""
    name = site_name()
    brand, dot, tld = name.partition(".")
    page = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    for key, val in (("{{SITE}}", name), ("{{BRAND}}", brand.capitalize() if name == name.lower() else brand), ("{{TLD}}", dot + tld)):
        page = page.replace(key, html.escape(val))
    for f in ("style.css", "app.js", "i18n.js"):   # brauzer eski faylni ushlab qolmasligi uchun versiya
        try: page = page.replace(f"/static/{f}\"", f"/static/{f}?v={int((WEB_DIR / f).stat().st_mtime)}\"")
        except OSError: pass
    return HTMLResponse(page, headers={"Cache-Control": "no-cache"})


@app.get("/privacy")
def privacy_page():
    return HTMLResponse(legal.privacy(site_name(), bot_username(), ttl_days()))


@app.get("/terms")
def terms_page():
    return HTMLResponse(legal.terms(site_name(), bot_username()))


@app.get("/delete-account")
def delete_account_page():
    return HTMLResponse(legal.delete_account(site_name(), bot_username()))


@app.get("/uploads/{name}")
def uploaded(name: str):
    path = (UPLOAD_DIR / name).resolve()
    if path.parent != UPLOAD_DIR.resolve() or not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, headers={"Cache-Control": "public, max-age=31536000, immutable"})


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
