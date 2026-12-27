"""Telegram bot (sayt nomi SITE_NAME dan olinadi).

Vazifalari:
  1. Mini App: «Ilovani ochish» tugmasi va menyu tugmasi sayt(ilova)ni Telegram ichida ochadi.
  2. Saytga kirish: saytdagi «Telegram bilan kirish» havolasi botga olib keladi, START bosilsa kirish tasdiqlanadi.
  3. E'lon havolasi: t.me/<bot>?start=l123 -> shu e'lon ilovada ochiladi.
  4. Tez qidiruv: matn yozing -> eng arzon 5 ta e'lon.
  5. «💳 Mening balansim» tugmasi yoki /balans: balans, oxirgi amallar, TOPdagi e'lonlar.

Muhit o'zgaruvchilari: BOT_TOKEN, BOT_API_SECRET, API_URL (ichki, standart http://127.0.0.1:8000),
WEBAPP_URL (ochiq HTTPS manzil, Mini App uchun shart).
"""
import asyncio
import html
import logging
import os
from urllib.parse import quote

import httpx
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (BotCommand, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, MenuButtonWebApp, Message, ReplyKeyboardMarkup, WebAppInfo)

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
WEBAPP_URL = os.getenv("WEBAPP_URL", "").rstrip("/")
BOT_SECRET = os.getenv("BOT_API_SECRET", "")
SITE_NAME = (os.getenv("SITE_NAME") or "ASVA").strip()
log = logging.getLogger("zapchast-bot")
dp = Dispatcher()
BALANCE_KB = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="💳 Mening balansim")]], resize_keyboard=True)


def num(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def app_button(text: str, query: str = "") -> InlineKeyboardMarkup | None:
    """Mini App tugmasi. Telegram faqat HTTPS manzilni qabul qiladi."""
    if not WEBAPP_URL.startswith("https://"):
        return None
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=text, web_app=WebAppInfo(url=WEBAPP_URL + query))]])


async def api(method: str, path: str, **kw):
    async with httpx.AsyncClient(timeout=10) as c:
        return await c.request(method, f"{API_URL}/api{path}", **kw)


WARN_UZ = ("⚠️ <b>Diqqat: firibgarlardan ehtiyot bo'ling!</b>\n\n"
           "• {site} faqat e'lonlar maydoni. Narx va to'lovni sotuvchi bilan o'zingiz kelishasiz, biz to'lovda vositachi emasmiz.\n"
           "• Sotuvchida ✅ <b>«Tasdiqlangan sotuvchi»</b> belgisi borligini tekshiring. Belgisiz sotuvchidan ehtiyot bo'ling.\n"
           "• Mahsulotni ko'rmasdan oldindan pul o'tkazmang. Juda arzon narxga shubha bilan qarang.\n"
           "• Shubhali e'lonni e'londagi «Shikoyat qilish» orqali xabar qiling.\n\n"
           "Davom etish uchun o'qiganingizni tasdiqlang:")
WARN_RU = ("⚠️ <b>Внимание: берегитесь мошенников!</b>\n\n"
           "• {site} — только площадка объявлений. Цену и оплату вы согласуете с продавцом сами, мы не посредник в оплате.\n"
           "• Проверяйте у продавца значок ✅ <b>«Проверенный продавец»</b>. С продавцами без значка будьте осторожны.\n"
           "• Не переводите деньги вперёд, не увидев товар. Слишком низкая цена — повод для сомнений.\n"
           "• О подозрительном объявлении сообщите через «Пожаловаться» в объявлении.\n\n"
           "Чтобы продолжить, подтвердите, что прочитали:")


def is_ru(u) -> bool:
    return (getattr(u, "language_code", "") or "").lower().startswith("ru")


async def needs_warning(uid: int) -> bool:
    """Foydalanuvchi ogohlantirishni hali tasdiqlamagan bo'lsa True. Server javob bermasa, foydalanuvchini to'smaymiz."""
    try:
        r = await api("POST", "/bot/safety", headers={"X-Bot-Secret": BOT_SECRET}, json={"id": uid})
        return r.status_code == 200 and not r.json().get("acked")
    except (httpx.HTTPError, ValueError):
        return False


async def send_warning(m: Message, arg: str):
    """Qisqa ogohlantirish + «Tushundim» tugmasi. arg: asl START parametri; tasdiqdan keyin shu davom ettiriladi."""
    ru = is_ru(m.from_user)
    text = (WARN_RU if ru else WARN_UZ).format(site=html.escape(SITE_NAME))
    btn = "✅ Прочитал(а), понятно" if ru else "✅ O'qidim, tushundim"
    await m.answer(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=btn, callback_data=("ok:" + arg)[:64])]]))


async def run_start(m: Message, u, arg: str):
    """START parametriga ko'ra: saytga kirish, e'lon yoki oddiy salomlashuv."""
    if arg.startswith("login_"):
        nonce = arg[len("login_"):]
        r = await api("POST", f"/auth/nonce/{nonce}/confirm", headers={"X-Bot-Secret": BOT_SECRET},
                      json={"id": u.id, "first_name": u.first_name or "", "last_name": u.last_name or "", "username": u.username or ""})
        if r.status_code == 200:
            warn = "" if u.username else ("\n\n⚠️ Sizda Telegram <b>username</b> yo'q. E'lon berish uchun Sozlamalar → Username "
                                          "bo'limida o'rnating, aks holda xaridorlar sizga yoza olmaydi.")
            await m.answer("✅ Tayyor! Saytga qayting: siz tizimga kirdingiz." + warn, parse_mode="HTML",
                           reply_markup=app_button("Ilovani Telegramda ochish"))
        else:
            await m.answer("Kirish havolasi eskirgan yoki ishlatilgan. Saytda «Telegram bilan kirish»ni qaytadan bosing.")
        return
    if arg.startswith("l") and arg[1:].isdigit():
        lid = int(arg[1:])
        r = await api("GET", f"/listings/{lid}")
        if r.status_code != 200:
            return await m.answer("E'lon topilmadi.")
        l = r.json()
        price = f"{num(l['price'])} so'm" if l["price"] > 0 else "Kelishiladi"
        text = f"<b>{html.escape(l['title'])}</b>\n💰 {price}\n📍 {html.escape(l['city'])}"
        mk = app_button("E'lonni ochish", f"/?l={lid}")
        if not mk:
            text += f"\n\n{WEBAPP_URL or API_URL}/#/listing/{lid}"
        return await m.answer(text, parse_mode="HTML", reply_markup=mk)
    await greet(m)


@dp.message(CommandStart(deep_link=True))
async def start_deeplink(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if await needs_warning(m.from_user.id):
        return await send_warning(m, arg)
    await run_start(m, m.from_user, arg)


@dp.callback_query(F.data.startswith("ok:"))
async def warning_ok(q: CallbackQuery):
    """«Tushundim» tugmasi: tasdiq saqlanadi, tugma olib tashlanadi va to'xtatilgan START davom etadi."""
    u, arg = q.from_user, q.data[3:]
    try:
        r = await api("POST", "/bot/safety/ack", headers={"X-Bot-Secret": BOT_SECRET},
                      json={"id": u.id, "first_name": u.first_name or "", "last_name": u.last_name or "", "username": u.username or ""})
        ok = r.status_code == 200
    except httpx.HTTPError:
        ok = False
    if not ok:
        return await q.answer("Hozir saqlab bo'lmadi, tugmani qayta bosing.", show_alert=True)
    await q.answer("✅")
    if q.message:
        try:
            await q.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        await run_start(q.message, u, arg)


@dp.message(CommandStart())
@dp.message(Command("app"))
async def start_plain(m: Message):
    if m.from_user and await needs_warning(m.from_user.id):
        return await send_warning(m, "")
    await greet(m)


async def greet(m: Message):
    text = (f"Assalomu alaykum! 🚲🚗\n<b>{html.escape(SITE_NAME)}</b>: velosiped va avtomobil ehtiyot qismlarini arzon sotuvchilardan toping.\n\n"
            "• Narxlarni solishtiring\n• Sotuvchi bilan Telegramda o'zingiz kelishing (narx, to'lov, yetkazib berish)\n\n"
            "Qismning nomini yozing, men eng arzon e'lonlarni topaman. Masalan: <i>tormoz kolodkasi</i>")
    mk = app_button("Ilovani ochish")
    if not mk:
        text += f"\n\nSayt: {WEBAPP_URL or API_URL}"
    await m.answer(text, parse_mode="HTML", reply_markup=mk)
    await m.answer("Balansingizni pastdagi tugma yoki /balans orqali ko'rasiz.", reply_markup=BALANCE_KB)


@dp.message(Command("balans"))
@dp.message(F.text == "💳 Mening balansim")
async def my_balance(m: Message):
    """«Mening balansim»: balans, oxirgi amallar va hozir TOPda turgan e'lonlar."""
    try:
        r = await api("POST", "/bot/balance", headers={"X-Bot-Secret": BOT_SECRET}, json={"id": m.from_user.id})
    except httpx.HTTPError:
        return await m.answer("Hozir balansni ko'rsatib bo'lmadi, birozdan keyin urinib ko'ring.")
    if r.status_code != 200:
        return await m.answer("Hozir balansni ko'rsatib bo'lmadi, birozdan keyin urinib ko'ring.")
    d = r.json()
    if not d.get("registered"):
        return await m.answer("Siz hali ro'yxatdan o'tmagansiz. Ilovani oching va Telegram bilan kiring.", reply_markup=app_button("Ilovani ochish"))
    if d.get("banned"):
        return await m.answer("Akkauntingiz bloklangan.")
    lines = [f"💳 <b>Balans: {num(d['balance'])} so'm</b>",
             f"TOP narxi: {num(d['price_per_day'])} so'm/kun (3–7 kun)."]
    if d["top"]:
        lines += ["", "🔝 <b>Hozir TOPda:</b>"] + [f"• {html.escape(t['title'])} — {t['top_until'][:10]} gacha" for t in d["top"]]
    if d["transactions"]:
        lines += ["", "<b>Oxirgi amallar:</b>"] + [
            f"{'➕' if t['amount'] > 0 else '➖'} {num(abs(t['amount']))} so'm · {html.escape(t['note'] or ('To‘ldirish' if t['amount'] > 0 else 'TOP'))} · {t['created_at'][:10]}"
            for t in d["transactions"]]
    lines += ["", "Balansni to'ldirish va TOPga chiqarish: ilovada «Mening e'lonlarim» bo'limi."]
    await m.answer("\n".join(lines), parse_mode="HTML", reply_markup=app_button("Mening e'lonlarim", "/?go=my"))


@dp.message(F.contact)
async def got_contact(m: Message):
    """Tekshiruv uchun raqam: faqat o'z akkauntining raqami qabul qilinadi (boshqa kontaktni yuborib bo'lmaydi)."""
    ru = is_ru(m.from_user)
    if m.contact.user_id != m.from_user.id:
        return await m.answer("Это не ваш номер. Нажмите кнопку «📱 Raqamimni yuborish»." if ru else "Bu sizning raqamingiz emas. «📱 Raqamimni yuborish» tugmasini bosing.")
    try:
        r = await api("POST", "/bot/phone", headers={"X-Bot-Secret": BOT_SECRET}, json={"id": m.from_user.id, "phone": m.contact.phone_number})
    except httpx.HTTPError:
        r = None
    if r is None or r.status_code != 200:
        return await m.answer("Не удалось сохранить, попробуйте ещё раз позже." if ru else "Hozir saqlab bo'lmadi, birozdan keyin qayta yuboring.")
    if not r.json().get("ok"):
        return await m.answer("Сейчас номер не требуется, мы его не сохранили." if ru else "Hozir raqam so'ralmagan, uni saqlamadik.", reply_markup=BALANCE_KB)
    await m.answer("✅ Номер получен. Модератор проверит его вместе с документами." if ru else "✅ Raqam qabul qilindi. Moderator uni hujjatlar bilan birga tekshiradi.", reply_markup=BALANCE_KB)


@dp.callback_query(F.data.startswith("rate:"))
async def rate_cb(q: CallbackQuery):
    """Eslatmadagi yulduz tugmasi: baho saqlanadi, tugmalar olib tashlanadi."""
    try:
        _, sid, n = q.data.split(":")
        r = await api("POST", "/bot/rate", headers={"X-Bot-Secret": BOT_SECRET}, json={"id": q.from_user.id, "seller_id": int(sid), "rating": int(n)})
    except (ValueError, httpx.HTTPError):
        return await q.answer("Hozir saqlab bo'lmadi, keyinroq urinib ko'ring.", show_alert=True)
    if r.status_code != 200:
        return await q.answer("Baholash mumkin emas.", show_alert=True)
    await q.answer("Rahmat!")
    if q.message:
        text = (q.message.html_text or "").split("\n")[0]
        try:
            await q.message.edit_text(f"{text}\nSizning bahoyingiz: {'★' * int(n)}{'☆' * (5 - int(n))}. Rahmat!", parse_mode="HTML",
                                      reply_markup=app_button("Sharh yozish", f"/?go=seller{sid}"))
        except Exception:
            pass


@dp.message(F.text & ~F.text.startswith("/"))
async def search(m: Message):
    q = m.text.strip()[:100]
    r = await api("GET", "/listings", params={"q": q, "sort": "price_asc"})
    if r.status_code != 200:
        return await m.answer("Hozir qidirib bo'lmadi, birozdan keyin urinib ko'ring.")
    data = r.json()
    if not data["items"]:
        return await m.answer("Hech narsa topilmadi 😕 Boshqacha yozib ko'ring.")
    st = data["stats"]
    head = f"<b>«{html.escape(q)}»</b>: {data['total']} ta e'lon"
    if st and st["count"] >= 2:
        head += f"\n💰 Eng arzon {num(st['min'])} · o'rtacha {num(st['median'])} · eng qimmat {num(st['max'])} so'm"
    lines, rows = [head, ""], []
    for l in data["items"][:5]:
        price = f"{num(l['price'])} so'm" if l["price"] > 0 else "Kelishiladi"
        lines.append(f"• {html.escape(l['title'])} — <b>{price}</b>, {html.escape(l['city'])}")
        if WEBAPP_URL.startswith("https://"):
            rows.append([InlineKeyboardButton(text=f"{l['title'][:30]} · {price}", web_app=WebAppInfo(url=f"{WEBAPP_URL}/?l={l['id']}"))])
    if WEBAPP_URL.startswith("https://"):
        rows.append([InlineKeyboardButton(text="Barchasini ilovada ko'rish", web_app=WebAppInfo(url=f"{WEBAPP_URL}/?q={quote(q)}"))])
    await m.answer("\n".join(lines), parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows) if rows else None)


async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(os.environ["BOT_TOKEN"])
    await bot.set_my_commands([BotCommand(command="start", description="Boshlash"), BotCommand(command="balans", description="Mening balansim"),
                               BotCommand(command="app", description="Ilovani ochish")])
    if WEBAPP_URL.startswith("https://"):   # pastki chap «Menyu» tugmasi ilovani ochadi
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text=SITE_NAME.split(".")[0].capitalize()[:16], web_app=WebAppInfo(url=WEBAPP_URL)))
    else:
        log.warning("WEBAPP_URL (HTTPS) berilmagan: Mini App tugmalari o'chirilgan. README'ga qarang.")
    if not BOT_SECRET:
        log.warning("BOT_API_SECRET yo'q: saytga Telegram orqali kirish ishlamaydi.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
