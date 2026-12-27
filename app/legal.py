"""Huquqiy sahifalar: /privacy, /terms, /delete-account. JavaScript'siz ochiladi (do'kon tekshiruvchilari va qidiruv botlari uchun ham).
Matnda faqat sayt haqiqatan qiladigan narsalar yozilgan: kod o'zgarsa, shu yerni ham yangilang."""
import html
import os

UPDATED = "27.12.2026"

CSS = """:root{color-scheme:light dark;--bg:#fff;--ink:#141414;--mut:#55554f;--line:#ddd}
@media (prefers-color-scheme:dark){:root{--bg:#10100e;--ink:#f4f4ef;--mut:#b5b5ac;--line:#33332f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 Poppins,system-ui,-apple-system,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main{max-width:680px;margin:0 auto;padding:calc(20px + env(safe-area-inset-top)) 16px 64px}h1{font-size:1.7rem;line-height:1.2;margin:18px 0 6px}h2{font-size:1.15rem;margin:28px 0 6px}
p,ul,ol{margin:8px 0}ul,ol{padding-left:22px}li{margin:5px 0}.mut{color:var(--mut);font-size:.92rem}a{color:inherit;text-underline-offset:3px}
nav{display:flex;flex-wrap:wrap;gap:4px 18px}nav a{display:inline-flex;align-items:center;min-height:44px}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 22px;border-radius:999px;background:#ffe94a;color:#111;font-weight:600;text-decoration:none}
hr{border:0;border-top:1px solid var(--line);margin:40px 0}"""


def contact_email() -> str:
    return (os.getenv("CONTACT_EMAIL") or "").strip()


def owner_name() -> str:
    """Sayt egasi (ism yoki tashkilot). Play Console'dagi ishlab chiquvchi nomi bilan bir xil bo'lsin."""
    return (os.getenv("OWNER_NAME") or "").strip()


def _contact(bot: str) -> str:
    out = []
    if contact_email():
        e = html.escape(contact_email())
        out.append(f'<a href="mailto:{e}">{e}</a>')
    if bot:
        b = html.escape(bot)
        out.append(f'Telegram: <a href="https://t.me/{b}">@{b}</a>')
    return ", ".join(out) or "—"


def _page(title: str, body: str, site: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)} | {html.escape(site)}</title><link rel="icon" href="/static/icons/icon-192.png"><style>{CSS}</style></head>
<body><main><nav aria-label="Sahifalar"><a href="/">← {html.escape(site)}</a><a href="/privacy">Maxfiylik</a><a href="/terms">Shartlar</a><a href="/delete-account">Hisobni o'chirish</a></nav>
{body}</main></body></html>"""


def privacy(site: str, bot: str, ttl: int) -> str:
    s, ct = html.escape(site), _contact(bot)
    own = html.escape(owner_name())
    uz_own = f" Xizmat egasi: {own}." if own else ""
    ru_own = f" Владелец сервиса: {own}." if own else ""
    en_own = f" Operated by {own}." if own else ""
    return _page("Maxfiylik siyosati", f"""
<h1>Maxfiylik siyosati</h1><p class="mut">Yangilangan: {UPDATED} · <a href="#ru">Русский</a> · <a href="#en">English</a></p>
<p>{s} — avto, skuter, velosiped va asbob ehtiyot qismlari e'lonlari xizmati (sayt, Telegram bot va ilova).{uz_own}</p>
<h2>Qanday ma'lumot saqlanadi</h2><ul>
<li><b>Telegram profili:</b> Telegram ID, ism, familiya va username. Ularni kirganingizda Telegram beradi. Parolingizni olmaymiz. Telefon raqamingizni faqat «Tasdiqlangan sotuvchi» tekshiruvida, o'zingiz yuborsangiz olamiz.</li>
<li><b>Tasdiqlangan sotuvchi tekshiruvi (ixtiyoriy):</b> YTT yoki MCHJ hujjati, tashkilot nomi, rahbar F.I.Sh., STIR va Telegram telefon raqami. Ular ochiq ko'rinmaydi, faqat moderatorlar ko'radi.</li>
<li><b>Siz joylagan narsalar:</b> e'lonlar, narx, viloyat va tuman, rasmlar, profil rasmi va banner, baholar, shikoyatlar va murojaatlar.</li>
<li><b>Xizmatdan foydalanish:</b> savat, sevimlilar, kuzatuvlar, ko'rilgan e'lonlar, oxirgi 20 ta qidiruv, buyurtmalar, bildirishnomalar va balans yozuvlari.</li></ul>
<p>Qurilmangizning aniq joylashuvi, kontaktlari va fayllari o'qilmaydi. Faqat o'zingiz tanlagan rasm yuklanadi. Reklama va kuzatuv (analitika) xizmatlari yo'q.</p>
<h2>Nima uchun kerak</h2><p>Hisobingizga kirish, e'lonlarni ko'rsatish, buyurtmani sotuvchiga yetkazish, bildirishnoma yuborish va firibgarlikka qarshi moderatsiya uchun.</p>
<h2>Kim ko'radi</h2><ul>
<li><b>Hamma:</b> e'lonlaringiz, ismingiz, profil rasmingiz, hudud va baholar. Username faqat tizimga kirgan foydalanuvchilarga ko'rinadi.</li>
<li><b>Buyurtmada:</b> sotuvchi sizning ismingiz, username'ingiz va buyurtma tarkibini, siz esa sotuvchining username'ini olasiz.</li>
<li><b>Moderatorlar:</b> shikoyat, murojaat va balans masalalarini ko'rib chiqish hamda sotuvchi hujjatlarini tekshirish uchun.</li>
<li><b>Texnik xizmatlar:</b> Telegram (kirish va xabarlar) va server provayderi. Server O'zbekistondan tashqarida bo'lishi mumkin.</li></ul>
<p>Ma'lumotlaringizni sotmaymiz.</p>
<h2>Qancha saqlanadi</h2><p>E'lon {ttl} kun faol turadi, bildirishnomalar 60 kun saqlanadi. Qolgan ma'lumotlar hisobingiz o'chirilguncha turadi. Kirish sessiyasi 30 kundan keyin tugaydi.</p>
<h2>O'chirish va tuzatish</h2><p>Hisobingizni istalgan vaqtda <a href="/delete-account">o'zingiz o'chira olasiz</a>. Zaxira nusxalarda ma'lumot 30 kungacha qolishi mumkin. Botdan allaqachon yuborilgan Telegram xabarlari qabul qilganlarning chatida qoladi.</p>
<h2>Bolalar</h2><p>Xizmat 13 yoshga to'lmaganlar uchun mo'ljallanmagan.</p>
<h2>Bog'lanish</h2><p>{ct}</p>
<hr><section lang="ru" id="ru"><h1>Политика конфиденциальности</h1><p class="mut">Обновлено: {UPDATED}</p>
<p>{s} — сервис объявлений о запчастях для авто, скутеров, велосипедов и инструментов (сайт, Telegram-бот и приложение).{ru_own}</p>
<h2>Какие данные хранятся</h2><ul>
<li><b>Профиль Telegram:</b> ID, имя, фамилия и username. Их передаёт Telegram при входе. Пароль мы не получаем. Номер телефона получаем только при проверке продавца, если вы сами его отправите.</li>
<li><b>Проверка продавца (по желанию):</b> документ ИП (YTT) или ООО (MCHJ), название, ФИО руководителя, ИНН и номер телефона Telegram. Публично они не показываются, их видят только модераторы.</li>
<li><b>То, что вы публикуете:</b> объявления, цены, область и район, фото, аватар и баннер, отзывы, жалобы и обращения.</li>
<li><b>Использование сервиса:</b> корзина, избранное, подписки, просмотренные объявления, последние 20 поисков, заказы, уведомления и записи баланса.</li></ul>
<p>Мы не читаем точное местоположение, контакты и файлы устройства. Загружается только выбранное вами фото. Рекламных и аналитических сервисов нет.</p>
<h2>Зачем</h2><p>Для входа, показа объявлений, передачи заказа продавцу, уведомлений и защиты от мошенничества.</p>
<h2>Кто видит</h2><ul>
<li><b>Все:</b> ваши объявления, имя, аватар, регион и отзывы. Username виден только вошедшим пользователям.</li>
<li><b>При заказе:</b> продавец получает ваше имя, username и состав заказа, вы получаете username продавца.</li>
<li><b>Модераторы:</b> для жалоб, обращений, вопросов по балансу и проверки документов продавца.</li>
<li><b>Технические сервисы:</b> Telegram (вход и сообщения) и хостинг-провайдер. Сервер может находиться за пределами Узбекистана.</li></ul>
<p>Мы не продаём ваши данные.</p>
<h2>Сроки и удаление</h2><p>Объявление активно {ttl} дн., уведомления хранятся 60 дней, сессия входа 30 дней. Остальное хранится до удаления аккаунта. Вы можете <a href="/delete-account">удалить аккаунт сами</a>. В резервных копиях данные могут оставаться до 30 дней. Уже отправленные ботом сообщения остаются в чатах получателей.</p>
<h2>Дети</h2><p>Сервис не предназначен для детей младше 13 лет.</p><h2>Контакты</h2><p>{ct}</p></section>
<hr><section lang="en" id="en"><h1>Privacy policy</h1><p class="mut">Updated: {UPDATED}</p>
<p>{s} is a classifieds service for car, scooter, bicycle and tool parts (website, Telegram bot and app).{en_own}</p>
<h2>Data we store</h2><ul>
<li><b>Telegram profile:</b> Telegram ID, first and last name, username. Telegram provides these when you sign in. We never receive your password. We receive your phone number only for seller verification, if you choose to send it.</li>
<li><b>Seller verification (optional):</b> business registration document (YTT or MCHJ), business name, director's name, tax ID and Telegram phone number. These are never public; only moderators see them.</li>
<li><b>What you post:</b> listings, prices, region and district, photos, profile picture and banner, reviews, reports and support messages.</li>
<li><b>Service use:</b> cart, favourites, follows, viewed listings, your last 20 searches, orders, notifications and balance records.</li></ul>
<p>We do not read precise location, contacts or device files. Only photos you choose are uploaded. There are no advertising or analytics services.</p>
<h2>Purpose</h2><p>Signing you in, showing listings, passing orders to sellers, sending notifications, and moderation against fraud.</p>
<h2>Who sees it</h2><ul>
<li><b>Everyone:</b> your listings, name, profile picture, region and reviews. Usernames are shown to signed-in users only.</li>
<li><b>On an order:</b> the seller receives your name, username and the order contents; you receive the seller's username.</li>
<li><b>Moderators:</b> to handle reports, support messages and balance questions, and to check seller documents.</li>
<li><b>Service providers:</b> Telegram (sign-in and messages) and our hosting provider. Servers may be outside Uzbekistan.</li></ul>
<p>We do not sell your data. Data is sent over HTTPS.</p>
<h2>Retention and deletion</h2><p>Listings stay active for {ttl} days, notifications are kept 60 days, sign-in sessions 30 days. Everything else is kept until you <a href="/delete-account">delete your account</a>. Backups may hold data for up to 30 days. Telegram messages the bot already sent stay in recipients' chats.</p>
<h2>Children</h2><p>The service is not intended for children under 13.</p><h2>Contact</h2><p>{ct}</p></section>""", site)


def terms(site: str, bot: str) -> str:
    s, ct = html.escape(site), _contact(bot)
    return _page("Foydalanish shartlari", f"""
<h1>Foydalanish shartlari</h1><p class="mut">Yangilangan: {UPDATED} · <a href="#ru">Русский</a></p>
<ol><li><b>{s} — e'lonlar maydoni.</b> Oldi-sotdi, to'lov va yetkazib berishni xaridor va sotuvchi Telegramda o'zaro kelishadi. {s} bu bitimda tomon ham, to'lov vositachisi ham emas.</li>
<li><b>Sotuvchi</b> e'londagi ma'lumot, rasm va narx to'g'riligiga hamda mahsulotni sotish huquqiga o'zi javob beradi.</li>
<li><b>Taqiqlanadi:</b> o'g'irlangan, qalbaki yoki qonunda taqiqlangan mahsulot, yolg'on e'lon, spam, haqorat, boshqalar nomidan ish ko'rish.</li>
<li><b>«Tasdiqlangan sotuvchi»</b> belgisini moderator beradi. U mahsulot sifati yoki bitim natijasiga kafolat emas. Mahsulotni ko'rmasdan oldindan pul o'tkazmang.</li>
<li><b>Moderatsiya:</b> qoidani buzgan e'lon yashirilishi yoki o'chirilishi, hisob bloklanishi mumkin. Shubhali e'lonni «Shikoyat qilish» orqali xabar qiling.</li>
<li><b>Balans</b> faqat e'lonni TOPga chiqarish kabi ichki xizmatlarga ishlatiladi. Xato to'ldirilgan bo'lsa, bizga yozing.</li>
<li><b>Hisobni o'chirish:</b> istalgan vaqtda <a href="/delete-account">o'zingiz o'chirasiz</a>.</li>
<li>Shartlar o'zgarsa, shu sahifadagi sana yangilanadi.</li></ol>
<h2>Bog'lanish</h2><p>{ct}</p>
<hr><section lang="ru" id="ru"><h1>Условия использования</h1><p class="mut">Обновлено: {UPDATED}</p>
<ol><li><b>{s} — площадка объявлений.</b> Покупку, оплату и доставку покупатель и продавец согласуют сами в Telegram. {s} не является стороной сделки и не посредник в оплате.</li>
<li><b>Продавец</b> отвечает за достоверность объявления, фото и цены и за право продавать товар.</li>
<li><b>Запрещены:</b> краденые, поддельные и запрещённые законом товары, ложные объявления, спам, оскорбления, выдача себя за других.</li>
<li><b>Значок «Проверенный продавец»</b> выдаёт модератор. Он не гарантирует качество товара или исход сделки. Не переводите деньги вперёд, не увидев товар.</li>
<li><b>Модерация:</b> объявление с нарушением может быть скрыто или удалено, аккаунт заблокирован. О подозрительном объявлении сообщите через «Пожаловаться».</li>
<li><b>Баланс</b> используется только для внутренних услуг, например вывода объявления в ТОП. При ошибочном пополнении напишите нам.</li>
<li><b>Удаление аккаунта:</b> <a href="/delete-account">в любое время самостоятельно</a>.</li>
<li>При изменении условий обновляется дата на этой странице.</li></ol><h2>Контакты</h2><p>{ct}</p></section>""", site)


def delete_account(site: str, bot: str) -> str:
    s, ct = html.escape(site), _contact(bot)
    return _page("Hisobni o'chirish", f"""
<h1>{s} hisobini o'chirish</h1><p class="mut"><a href="#ru">Русский</a> · <a href="#en">English</a></p>
<ol><li>Quyidagi tugmani bosing va Telegram orqali kiring.</li><li><b>Sozlamalar</b> sahifasining pastidagi «Hisobni o'chirish» bo'limini oching.</li><li>«Hisobimni butunlay o'chirish» ni bosib, tasdiqlang.</li></ol>
<p><a class="btn" href="/#/settings">Sozlamalarni ochish</a></p>
<p><b>Darhol o'chadi:</b> profil, e'lonlar va rasmlar, savat, sevimlilar, buyurtmalar, baholar, murojaatlar, tekshiruv hujjatlari va telefon raqami, balans va uning tarixi. Qaytarib bo'lmaydi.</p>
<p><b>Qoladi:</b> zaxira nusxalarda 30 kungacha, bot yuborgan xabarlar esa qabul qilganlarning chatida.</p>
<p>Kira olmasangiz, bizga yozing: {ct}</p>
<hr><section lang="ru" id="ru"><h1>Удаление аккаунта {s}</h1>
<ol><li>Нажмите кнопку и войдите через Telegram.</li><li>Внизу страницы <b>«Настройки»</b> откройте раздел «Удаление аккаунта».</li><li>Нажмите «Удалить мой аккаунт навсегда» и подтвердите.</li></ol>
<p><a class="btn" href="/#/settings">Открыть настройки</a></p>
<p><b>Удаляется сразу:</b> профиль, объявления и фото, корзина, избранное, заказы, отзывы, обращения, документы проверки и номер телефона, баланс и его история. Отменить нельзя.</p>
<p><b>Остаётся:</b> в резервных копиях до 30 дней; сообщения, отправленные ботом, в чатах получателей.</p><p>Не получается войти? Напишите нам: {ct}</p></section>
<hr><section lang="en" id="en"><h1>Delete your {s} account</h1>
<ol><li>Press the button and sign in with Telegram.</li><li>At the bottom of <b>Settings (Sozlamalar)</b>, open “Hisobni o'chirish” (Delete account).</li><li>Press “Hisobimni butunlay o'chirish” and confirm.</li></ol>
<p><a class="btn" href="/#/settings">Open settings</a></p>
<p><b>Deleted immediately:</b> profile, listings and photos, cart, favourites, orders, reviews, support messages, verification documents and phone number, balance and its history. This cannot be undone.</p>
<p><b>Kept:</b> backups for up to 30 days; Telegram messages the bot already sent, in recipients' chats.</p><p>Can't sign in? Contact us: {ct}</p></section>""", site)
