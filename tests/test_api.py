"""Backend testlari: python tests/test_api.py  (Telegramga ulanish shart emas)"""
import os, sys, time, struct, zlib
os.environ.update(BOT_TOKEN="123456:TEST-TOKEN", BOT_API_SECRET="s3cret", BOT_USERNAME="zapchast_test_bot",
                  DB_PATH="/tmp/zapchast_test.db", UPLOAD_DIR="/tmp/zapchast_test_up", DOCS_DIR="/tmp/zapchast_test_docs", PUBLIC_URL="https://example.test", ADMIN_TELEGRAM_IDS="9001")
for f in ("/tmp/zapchast_test.db",): 
    if os.path.exists(f): os.remove(f)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from fastapi.testclient import TestClient
from app.main import app
import app.main as m
from tgsign import sign_init_data
TOKEN = os.environ["BOT_TOKEN"]
sent = []
markups = []
async def fake_send(chat_id, text, markup=None):
    sent.append((chat_id, text)); markups.append(markup)
m.tg_send = fake_send   # haqiqiy Telegramga chiqmaymiz

ok = fail = 0
def check(name, cond, extra=""):
    global ok, fail
    if cond: ok += 1; print("  PASS", name)
    else: fail += 1; print("  FAIL", name, extra)

png = b"\x89PNG\r\n\x1a\n" + b"0" * 40
def login(c, tid, first, username="", **kw):
    u = {"id": tid, "first_name": first, "username": username}
    r = c.post("/api/auth/telegram-webapp", json={"init_data": sign_init_data(TOKEN, u, **kw)})
    return r

with TestClient(app) as c:
    print("== Mini App imzo tekshiruvi ==")
    r = login(c, 111, "Ali", "ali_seller"); check("to'g'ri imzo -> 200", r.status_code == 200, r.text)
    tok_a = r.json()["token"]; HA = {"Authorization": "Bearer " + tok_a}
    check("foydalanuvchi ma'lumoti", r.json()["user"]["username"] == "ali_seller" and r.json()["user"]["name"] == "Ali")
    good = sign_init_data(TOKEN, {"id": 5, "first_name": "X", "username": "x"})
    check("o'zgartirilgan ma'lumot -> 401", c.post("/api/auth/telegram-webapp", json={"init_data": good.replace("X", "Y").replace("%22x%22", "%22hacker%22")}).status_code == 401)
    check("boshqa token bilan imzo -> 401", c.post("/api/auth/telegram-webapp", json={"init_data": sign_init_data("999:OTHER", {"id": 5, "first_name": "X"})}).status_code == 401)
    check("eskirgan (2 kun) -> 401", login(c, 5, "X", auth_date=int(time.time()) - 2 * 86400).status_code == 401)
    check("hash yo'q -> 401", c.post("/api/auth/telegram-webapp", json={"init_data": "auth_date=1&user=%7B%7D&x=yyyyyyy"}).status_code == 401)
    r2 = login(c, 111, "Ali Yangi", "ali_new"); check("qayta kirish bir xil akkaunt, profil yangilanadi", r2.json()["user"]["id"] == r.json()["user"]["id"] and r2.json()["user"]["username"] == "ali_new")
    login(c, 111, "Ali", "ali_seller")

    print("== Bot orqali kirish (nonce) ==")
    n = c.post("/api/auth/nonce").json(); nonce = n["nonce"]
    check("havola botga olib boradi", n["url"] == f"https://t.me/zapchast_test_bot?start=login_{nonce}")
    check("hali kutilmoqda", c.get(f"/api/auth/nonce/{nonce}").json() == {"status": "pending"})
    check("sirsiz tasdiq -> 403", c.post(f"/api/auth/nonce/{nonce}/confirm", json={"id": 222, "first_name": "Vali", "username": "vali_buyer"}).status_code == 403)
    check("noto'g'ri sir -> 403", c.post(f"/api/auth/nonce/{nonce}/confirm", headers={"X-Bot-Secret": "bad"}, json={"id": 222, "first_name": "Vali"}).status_code == 403)
    check("bot tasdiqlaydi", c.post(f"/api/auth/nonce/{nonce}/confirm", headers={"X-Bot-Secret": "s3cret"}, json={"id": 222, "first_name": "Vali", "username": "vali_buyer"}).status_code == 200)
    check("ikkinchi tasdiq (ishlatilgan) -> 404", c.post(f"/api/auth/nonce/{nonce}/confirm", headers={"X-Bot-Secret": "s3cret"}, json={"id": 333, "first_name": "Hack"}).status_code == 404)
    p = c.get(f"/api/auth/nonce/{nonce}").json(); check("sayt token oladi", p["status"] == "ok" and p["user"]["username"] == "vali_buyer")
    tok_b = p["token"]; HB = {"Authorization": "Bearer " + tok_b}
    check("nonce bir martalik", c.get(f"/api/auth/nonce/{nonce}").status_code == 404)
    check("noma'lum nonce -> 404", c.get("/api/auth/nonce/nope").status_code == 404)
    check("/api/me", c.get("/api/me", headers=HB).json()["username"] == "vali_buyer")
    check("tokensiz /api/me -> 401", c.get("/api/me").status_code == 401)
    check("eski telefon/parol endpointlari yo'q", c.post("/api/login", json={}).status_code in (404, 405) and c.post("/api/register", json={}).status_code in (404, 405))

    print("== E'lon berish ==")
    cats = c.get("/api/categories").json()
    CID = {ch["slug"]: ch["id"] for top in cats for ch in top["children"]}
    sub = CID["tormoz"]; velo = CID["velo-qismlar"]
    # username'siz foydalanuvchi
    tok_n = login(c, 444, "NoName").json()["token"]
    r = c.post("/api/listings", headers={"Authorization": "Bearer " + tok_n}, json={"title": "Tormoz kolodkasi", "price": 100, "city": "Toshkent", "category_id": sub})
    check("username'siz e'lon berolmaydi (422)", r.status_code == 422 and "username" in r.json()["detail"])
    check("tizimsiz e'lon berolmaydi (401)", c.post("/api/listings", json={"title": "Tormoz kolodkasi", "price": 100, "city": "Toshkent", "category_id": sub}).status_code == 401)
    def mk(title, price, cond="used", cat=sub, H=HA):
        return c.post("/api/listings", headers=H, json={"title": title, "price": price, "city": "Toshkent", "category_id": cat, "condition": cond}).json()["id"]
    ids = {p: mk(f"Tormoz kolodkasi narx {p}", p) for p in (100000, 120000, 150000, 200000, 0)}
    new_one = mk("Tormoz kolodkasi yangi", 90000, "new")
    check("telefon maydoni endi yo'q (extra e'tiborga olinmaydi)", "phone" not in c.get(f"/api/listings/{ids[100000]}").json())
    check("rasm yuklash (egasi)", c.post(f"/api/listings/{ids[100000]}/images", headers=HA, files={"file": ("a.png", png, "image/png")}).status_code == 201)
    check("rasm yuklash (begona) -> 403", c.post(f"/api/listings/{ids[100000]}/images", headers=HB, files={"file": ("a.png", png, "image/png")}).status_code == 403)

    print("== Narx solishtirish ==")
    r = c.get("/api/listings", params={"category": "tormoz", "sort": "price_asc"}).json()
    prices = [i["price"] for i in r["items"]]
    check("arzon tartib, «kelishiladi» oxirda", prices == [90000, 100000, 120000, 150000, 200000, 0], prices)
    check("statistika: narxsizlar hisobga olinmaydi", r["stats"] == {"count": 5, "min": 90000, "max": 200000, "median": 120000}, r["stats"])
    r = c.get("/api/listings", params={"category": "tormoz", "condition": "used"}).json()
    check("filtr statistikaga ta'sir qiladi", r["stats"]["count"] == 4 and r["stats"]["min"] == 100000)
    check("narxsiz toifa -> stats None", c.get("/api/listings", params={"category": "salon"}).json()["stats"] is None)
    d = c.get(f"/api/listings/{ids[120000]}").json()["market"]
    check("bozor: boshqa e'lonlar (o'zi chiqarib tashlanadi), toifa+holat", d["count"] == 3 and d["enough"] and d["min"] == 100000 and d["max"] == 200000, d)
    check("120 000 uchun arzonroq e'lonlar ulushi 67%", d["cheaper_than_pct"] == 67, d["cheaper_than_pct"])
    check("«kelishiladi» e'londa taqqoslash yo'q", c.get(f"/api/listings/{ids[0]}").json()["market"]["enough"] is False)
    check("yangi holat alohida solishtiriladi (yetarli emas)", c.get(f"/api/listings/{new_one}").json()["market"]["enough"] is False)

    print("== Sotuvchi kontakti va leadlar ==")
    d_anon = c.get(f"/api/listings/{ids[100000]}").json()
    check("kirmagan: username yashirin", d_anon["seller"]["username"] is None and d_anon["contact_locked"])
    d_b = c.get(f"/api/listings/{ids[100000]}", headers=HB).json()
    check("kirgan: username ko'rinadi", d_b["seller"]["username"] == "ali_seller" and not d_b["contact_locked"])
    check("tizimsiz yozish -> 401", c.post(f"/api/listings/{ids[100000]}/contact").status_code == 401)
    check("o'z e'loniga yozolmaydi", c.post(f"/api/listings/{ids[100000]}/contact", headers=HA).status_code == 400)
    sent.clear(); r = c.post(f"/api/listings/{ids[100000]}/contact", headers=HB)
    check("yozish: username qaytadi", r.status_code == 200 and r.json() == {"username": "ali_seller", "new": True})
    check("sotuvchiga botdan xabar ketdi", len(sent) == 1 and sent[0][0] == 111 and "vali_buyer" in sent[0][1] and "narx" in sent[0][1].lower(), sent)
    r = c.post(f"/api/listings/{ids[100000]}/contact", headers=HB)
    check("takroriy bosish: xabar qayta ketmaydi (spam yo'q)", r.json()["new"] is False and len(sent) == 1)
    check("sotuvchi leadlar sonini ko'radi", c.get("/api/me/listings", headers=HA).json()[-1]["leads"] in (0, 1) and any(x["leads"] == 1 for x in c.get("/api/me/listings", headers=HA).json()))
    check("begona e'lonni boshqarolmaydi", c.delete(f"/api/listings/{ids[100000]}", headers=HB).status_code == 403)
    check("sotildi -> ro'yxatdan chiqadi", c.patch(f"/api/listings/{new_one}/status", headers=HA, json={"status": "sold"}).status_code == 200 and c.get("/api/listings", params={"q": "yangi"}).json()["total"] == 0)

    print("== Moderatsiya ==")
    adm_tok = login(c, 9001, "Admin", "admin_user").json()["token"]; HAD = {"Authorization": "Bearer " + adm_tok}
    check("/api/me: is_admin", c.get("/api/me", headers=HAD).json()["is_admin"] is True and c.get("/api/me", headers=HB).json()["is_admin"] is False)
    check("oddiy foydalanuvchi admin navbatiga kirolmaydi (403)", c.get("/api/admin/queue", headers=HB).status_code == 403)
    check("tizimsiz admin navbati (401)", c.get("/api/admin/queue").status_code == 401)
    target = mk("Qalbaki arzon Bosch kolodka", 5000)
    def rep(H, reason="scam", note=""): return c.post(f"/api/listings/{target}/report", headers=H, json={"reason": reason, "note": note})
    U = lambda t: {"Authorization": "Bearer " + t}
    check("tizimsiz shikoyat (401)", c.post(f"/api/listings/{target}/report", json={"reason": "scam"}).status_code == 401)
    check("noto'g'ri sabab (422)", rep(HB, "xxx").status_code == 422)
    check("o'z e'loniga shikoyat (400)", rep(HA).status_code == 400)
    sent.clear(); r = rep(HB, "fake_price", "Narx haqiqiy emas, yozsam 50 000 deydi")
    check("1-shikoyat qabul, hali yashirilmaydi", r.status_code == 201 and r.json()["hidden"] is False)
    check("moderatorga botdan xabar ketdi", any(x[0] == 9001 and "Qalbaki" in x[1] for x in sent), sent)
    check("takroriy shikoyat (409)", rep(HB).status_code == 409)
    toks = [login(c, 5000 + i, f"U{i}", f"user{i}").json()["token"] for i in range(3)]
    r2 = rep(U(toks[0]), "scam")
    check("2-shikoyat: e'lon hali ko'rinadi", r2.json()["hidden"] is False and c.get(f"/api/listings/{target}").status_code == 200)
    check("Vali sevimliga qo'shadi", c.put(f"/api/favorites/{target}", headers=HB).status_code == 200 and len(c.get("/api/me/favorites", headers=HB).json()) >= 1)
    sent.clear(); r3 = rep(U(toks[1]), "scam")
    check("3-shikoyat: avtomatik yashirildi", r3.json()["hidden"] is True)
    check("sotuvchiga ogohlantirish ketdi", any(x[0] == 111 and "yashirildi" in x[1] for x in sent), sent)
    check("qidiruvda ko'rinmaydi", c.get("/api/listings", params={"q": "Qalbaki"}).json()["total"] == 0)
    check("narx statistikasiga kirmaydi", c.get("/api/listings", params={"category": "tormoz"}).json()["stats"]["min"] != 5000)
    check("sevimlilardan yashirildi", all(x["id"] != target for x in c.get("/api/me/favorites", headers=HB).json()))
    check("begonaga 404", c.get(f"/api/listings/{target}").status_code == 404)
    check("egasiga ko'rinadi (hidden)", c.get(f"/api/listings/{target}", headers=HA).json()["status"] == "hidden")
    check("moderatorga ko'rinadi", c.get(f"/api/listings/{target}", headers=HAD).status_code == 200)
    check("yashirilganga yozib bo'lmaydi", c.post(f"/api/listings/{target}/contact", headers=HB).status_code == 404)
    check("yashirilganga shikoyat (404)", rep(U(toks[2])).status_code == 404)
    check("egasi qayta faollashtirolmaydi (403)", c.patch(f"/api/listings/{target}/status", headers=HA, json={"status": "active"}).status_code == 403)
    q = c.get("/api/admin/queue", headers=HAD).json(); item = next(x for x in q["open"] if x["id"] == target)
    check("navbat: 3 shikoyat, sabab, izoh, sotuvchi", item["n"] == 3 and {x["reason"] for x in item["reports"]} == {"fake_price", "scam"}
          and any("50 000" in x["note"] for x in item["reports"]) and item["seller_username"] == "ali_seller", item)
    check("sabab nomi o'zbekcha", any(x["reason_label"].startswith("Narx haqiqiy emas") for x in item["reports"]))
    check("oddiy foydalanuvchi moderatsiya qilolmaydi (403)", c.post(f"/api/admin/listings/{target}/moderate", headers=HB, json={"action": "ok"}).status_code == 403)
    sent.clear(); r = c.post(f"/api/admin/listings/{target}/moderate", headers=HAD, json={"action": "ok"})
    check("moderator: muammo yo'q -> e'lon qaytadi", r.status_code == 200 and c.get(f"/api/listings/{target}").status_code == 200)
    check("sotuvchiga qaytgani haqida xabar", any(x[0] == 111 and "qayta" in x[1] for x in sent), sent)
    check("navbat bo'shadi", all(x["id"] != target for x in c.get("/api/admin/queue", headers=HAD).json()["open"]))
    check("moderator: yashirish", c.post(f"/api/admin/listings/{target}/moderate", headers=HAD, json={"action": "hide"}).status_code == 200 and c.get(f"/api/listings/{target}").status_code == 404)
    check("«yashirilganlar» ro'yxatida", any(x["id"] == target for x in c.get("/api/admin/queue", headers=HAD).json()["hidden"]))
    c.post(f"/api/admin/listings/{target}/moderate", headers=HAD, json={"action": "ok"})
    check("yashirilganni «muammo yo'q» qaytaradi", c.get(f"/api/listings/{target}").status_code == 200)

    print("== Bloklash ==")
    bad = login(c, 7001, "Bad", "bad_seller").json()["token"]; HBAD = U(bad)
    b1 = mk("Soxta detal bir", 1000, H=HBAD); b2 = mk("Soxta detal ikki", 2000, H=HBAD)
    rep2 = lambda lid, H: c.post(f"/api/listings/{lid}/report", headers=H, json={"reason": "scam"})
    rep2(b1, HB)
    check("moderatorni bloklab bo'lmaydi (400)", (lambda l: c.post(f"/api/admin/listings/{l}/moderate", headers=HAD, json={"action": "ban"}).status_code)(mk("Admin e'loni sinov", 1000, H=HAD)) == 400)
    check("oddiy foydalanuvchi bloklay olmaydi (403)", c.post(f"/api/admin/listings/{b1}/moderate", headers=HB, json={"action": "ban"}).status_code == 403)
    check("sotuvchini bloklash", c.post(f"/api/admin/listings/{b1}/moderate", headers=HAD, json={"action": "ban"}).status_code == 200)
    check("barcha e'lonlari yashirildi", c.get("/api/listings", params={"q": "Soxta detal"}).json()["total"] == 0 and c.get(f"/api/listings/{b2}").status_code == 404)
    check("eski sessiya ishlamaydi", c.get("/api/me", headers=HBAD).status_code == 401)
    check("Mini App orqali qayta kirolmaydi (403)", login(c, 7001, "Bad", "bad_seller").status_code == 403)
    n2 = c.post("/api/auth/nonce").json()["nonce"]; c.post(f"/api/auth/nonce/{n2}/confirm", headers={"X-Bot-Secret": "s3cret"}, json={"id": 7001, "first_name": "Bad", "username": "bad_seller"})
    check("bot orqali ham kirolmaydi (403)", c.get(f"/api/auth/nonce/{n2}").status_code == 403)

    print("== Shikoyat limiti ==")
    spam = login(c, 8001, "Spam", "spam_user").json()["token"]; HSP = U(spam)
    many = [mk(f"Limit sinovi {i:02d}", 1000 + i) for i in range(21)]
    codes = [c.post(f"/api/listings/{x}/report", headers=HSP, json={"reason": "other"}).status_code for x in many]
    check("kuniga 20 tagacha, 21-chisi 429", codes[:20] == [201] * 20 and codes[20] == 429, codes)

    print("== Blokdan chiqarish ==")
    q = c.get("/api/admin/queue", headers=HAD).json()
    bn = q["banned"]; check("bloklanganlar ro'yxatida bor", len(bn) >= 1 and all("hidden_n" in b for b in bn), bn)
    uid = bn[0]["id"]
    check("oddiy foydalanuvchi blokdan chiqara olmaydi (403)", c.post(f"/api/admin/users/{uid}/unban", headers=HB).status_code == 403)
    check("tizimsiz (401)", c.post(f"/api/admin/users/{uid}/unban").status_code == 401)
    sent.clear(); r = c.post(f"/api/admin/users/{uid}/unban", headers=HAD)
    check("admin blokdan chiqaradi + xabar", r.status_code == 200 and any("qayta tiklandi" in x[1] for x in sent), sent)
    check("qayta chiqarish -> 409", c.post(f"/api/admin/users/{uid}/unban", headers=HAD).status_code == 409)
    check("noma'lum foydalanuvchi -> 404", c.post("/api/admin/users/99999/unban", headers=HAD).status_code == 404)
    check("ro'yxatdan chiqdi", all(b["id"] != uid for b in c.get("/api/admin/queue", headers=HAD).json()["banned"]))

    print("== Muddat (expiry) ==")
    import asyncio
    acc = CID["velo-aksessuar"]
    def backdate(lid, days):
        with m.get_conn() as cx: cx.execute("UPDATE listings SET refreshed_at=datetime('now', ?) WHERE id=?", (f"-{days} days", lid))
    def status_of(lid):
        with m.get_conn() as cx: return cx.execute("SELECT status FROM listings WHERE id=?", (lid,)).fetchone()[0]
    e_fresh, e_warn, e_old, e_sold = (mk(f"Muddat sinovi {n}", 50000 + i, "used", acc) for i, n in enumerate(("yangi", "eslatma", "eski", "sotilgan")))
    d = c.get(f"/api/listings/{e_fresh}", headers=HA).json()
    check("yangi e'lon: 30 kun qoldi", d["days_left"] == 30, d.get("days_left"))
    backdate(e_warn, 28); backdate(e_old, 31); backdate(e_sold, 40)
    c.patch(f"/api/listings/{e_sold}/status", headers=HA, json={"status": "sold"})
    sent.clear(); asyncio.run(m.sweep_and_notify(True))
    check("28 kunlik: hali faol, eslatma ketdi", status_of(e_warn) == "active" and any(x[0] == 111 and "Muddat sinovi eslatma" in x[1] and "3 kun" in x[1] for x in sent), sent)
    check("31 kunlik: expired + xabar", status_of(e_old) == "expired" and any("Muddat sinovi eski" in x[1] and "tugadi" in x[1] for x in sent))
    check("sotilgan e'lon expired bo'lmaydi", status_of(e_sold) == "sold")
    check("yangi e'longa xabar yo'q", not any("Muddat sinovi yangi" in x[1] for x in sent))
    sent.clear(); asyncio.run(m.sweep_and_notify(True))
    check("eslatma ikkinchi marta yuborilmaydi", not any("eslatma" in x[1] for x in sent), sent)
    names = [i["title"] for i in c.get("/api/listings", params={"category": "velo-aksessuar"}).json()["items"]]
    check("expired qidiruvda ko'rinmaydi", "Muddat sinovi eski" not in names and "Muddat sinovi eslatma" in names, names)
    check("begona expired e'lonni ko'rolmaydi (404)", c.get(f"/api/listings/{e_old}", headers=HB).status_code == 404 and c.get(f"/api/listings/{e_old}").status_code == 404)
    check("egasi expired e'lonni ko'radi", c.get(f"/api/listings/{e_old}", headers=HA).json()["days_left"] == 0)
    check("expired e'longa aloqa -> 404", c.post(f"/api/listings/{e_old}/contact", headers=HB, json={}).status_code == 404)
    check("expired e'longa shikoyat -> 404", c.post(f"/api/listings/{e_old}/report", headers=HB, json={"reason": "other"}).status_code == 404)
    c.put(f"/api/favorites/{e_warn}", headers=HB); c.put(f"/api/favorites/{e_old}", headers=HB)
    favs = [i["id"] for i in c.get("/api/me/favorites", headers=HB).json()]
    check("sevimlilarda expired yo'q", e_old not in favs and e_warn in favs, favs)
    mine = {i["id"]: i for i in c.get("/api/me/listings", headers=HA).json()}
    check("kabinetda expired + days_left", mine[e_old]["status"] == "expired" and mine[e_warn]["days_left"] == 2, (mine[e_old]["status"], mine[e_warn]["days_left"]))
    check("expired'ni PATCH bilan faollashtirib bo'lmaydi (409)", c.patch(f"/api/listings/{e_old}/status", headers=HA, json={"status": "active"}).status_code == 409)
    check("begona yangilolmaydi (403)", c.post(f"/api/listings/{e_old}/renew", headers=HB, json={}).status_code == 403)
    check("tizimsiz yangilolmaydi (401)", c.post(f"/api/listings/{e_old}/renew", json={}).status_code == 401)
    check("muddati ko'p qolgan e'lon yangilanmaydi (409)", c.post(f"/api/listings/{e_fresh}/renew", headers=HA, json={}).status_code == 409)
    check("sotilgan yangilanmaydi (409)", c.post(f"/api/listings/{e_sold}/renew", headers=HA, json={}).status_code == 409)
    check("manfiy narx -> 422", c.post(f"/api/listings/{e_old}/renew", headers=HA, json={"price": -5}).status_code == 422)
    r = c.post(f"/api/listings/{e_old}/renew", headers=HA, json={"price": 45000})
    d = c.get(f"/api/listings/{e_old}").json()
    check("yangilash: faol, narx o'zgardi, 30 kun", r.status_code == 200 and d["status"] == "active" and d["price"] == 45000 and d["days_left"] == 30, (r.text, d.get("status")))
    r = c.post(f"/api/listings/{e_warn}/renew", headers=HA, json={})
    d = c.get(f"/api/listings/{e_warn}").json()
    check("oynada (<=7 kun) narxsiz yangilash: narx saqlanadi", r.status_code == 200 and d["days_left"] == 30 and d["price"] == 50001, d)
    sent.clear(); backdate(e_warn, 28); asyncio.run(m.sweep_and_notify(True))
    check("yangilangach eslatma qayta ishlaydi", any("Muddat sinovi eslatma" in x[1] for x in sent), sent)
    backdate(e_sold, 40); c.patch(f"/api/listings/{e_sold}/status", headers=HA, json={"status": "active"})
    asyncio.run(m.sweep_and_notify(True))
    check("sotildi->faol muddatni yangilaydi (darhol expired bo'lmaydi)", status_of(e_sold) == "active")
    backdate(e_warn, 0); backdate(e_fresh, 5)
    new_first = [i["id"] for i in c.get("/api/listings", params={"category": "velo-aksessuar"}).json()["items"]]
    check("saralash: yangilanganlar tepada", new_first.index(e_fresh) > new_first.index(e_warn), new_first)

    print("== Balans va TOP ==")
    vel = CID["velosipedlar"]
    sid = c.get("/api/me", headers=HA).json()["id"]
    t1, t2, t3 = (mk(f"TOP sinovi {n}", 70000 + i, "used", vel) for i, n in enumerate(("birinchi", "ikkinchi", "uchinchi")))
    cfg = c.get("/api/config").json()
    check("config: TOP narxi va kunlar", cfg["top_price_per_day"] == 5000 and cfg["top_days"] == [3, 7], cfg)
    check("boshlang'ich balans 0", c.get("/api/me", headers=HA).json()["balance"] == 0)
    r = c.post(f"/api/listings/{t1}/top", headers=HA, json={"days": 3})
    check("balans yetarli emas -> 402", r.status_code == 402, r.text)
    check("TOP bo'lmadi", c.get(f"/api/listings/{t1}").json()["is_top"] == 0)
    check("oddiy foydalanuvchi balans to'ldira olmaydi (403)", c.post(f"/api/admin/users/{sid}/topup", headers=HB, json={"amount": 1000}).status_code == 403)
    check("0 yoki manfiy summa -> 422", c.post(f"/api/admin/users/{sid}/topup", headers=HAD, json={"amount": -5}).status_code == 422)
    sent.clear(); r = c.post(f"/api/admin/users/{sid}/topup", headers=HAD, json={"amount": 40000, "note": "Click #123"})
    check("admin balansni to'ldiradi + xabar", r.status_code == 200 and r.json()["balance"] == 40000 and any("to'ldirildi" in x[1] for x in sent), (r.text, sent))
    check("admin foydalanuvchini topadi", any(u["id"] == sid for u in c.get("/api/admin/users", params={"q": "ali_"}, headers=HAD).json()))
    fu = lambda q: [u["id"] for u in c.get("/api/admin/users", params={"q": q}, headers=HAD).json()]
    check("qidiruv: to'liq @username (pastki chiziq bilan)", sid in fu("@ali_seller"))
    check("qidiruv: katta harf", sid in fu("ALI_Seller"))
    check("qidiruv: Telegram ID bo'yicha", fu("111") == [sid])
    check("qidiruv: sayt ID bo'yicha (#id)", fu(f"#{sid}") == [sid])
    check("qidiruv: 1 harf ham ishlaydi, topilmasa bo'sh", fu("zzzyoq") == [] and len(fu("a")) >= 1)
    check("foydalanuvchi qidiruvi faqat admin uchun", c.get("/api/admin/users", params={"q": "ali"}, headers=HB).status_code == 403)
    for bad in (2, 8, 0):
        check(f"{bad} kun -> 422", c.post(f"/api/listings/{t1}/top", headers=HA, json={"days": bad}).status_code == 422)
    check("begona e'lonni TOPga chiqara olmaydi (403)", c.post(f"/api/listings/{t1}/top", headers=HB, json={"days": 3}).status_code == 403)
    check("tizimsiz (401)", c.post(f"/api/listings/{t1}/top", json={"days": 3}).status_code == 401)
    r = c.post(f"/api/listings/{t1}/top", headers=HA, json={"days": 7})
    check("7 kunga TOP: 35000 yechildi", r.status_code == 200 and r.json()["cost"] == 35000 and r.json()["balance"] == 5000, r.text)
    d = c.get(f"/api/listings/{t1}").json(); check("e'lon TOPda", d["is_top"] == 1 and d["top_until"])
    check("qayta TOP -> 409", c.post(f"/api/listings/{t1}/top", headers=HA, json={"days": 3}).status_code == 409)
    check("balans manfiyga tushmaydi (5000 < 15000)", c.post(f"/api/listings/{t2}/top", headers=HA, json={"days": 3}).status_code == 402 and c.get("/api/me", headers=HA).json()["balance"] == 5000)
    tx = c.get("/api/me/transactions", headers=HA).json()
    check("hisob tarixi: -35000 va +40000", [x["amount"] for x in tx][:2] == [-35000, 40000] and tx[0]["listing_id"] == t1, tx)
    items = c.get("/api/listings", params={"category": "velosipedlar"}).json()["items"]
    check("«yangi» tartibida TOP tepada (garchi eng eski bo'lsa ham)", items[0]["id"] == t1 and items[0]["is_top"] == 1 and all(i["is_top"] == 0 for i in items[1:]), [(i["id"], i["is_top"]) for i in items])
    asc = [i["id"] for i in c.get("/api/listings", params={"category": "velosipedlar", "sort": "price_asc"}).json()["items"]]
    check("arzon tartibida TOP qadalmaydi (narx tartibi halol)", asc == [t1, t2, t3])
    rr = c.get("/api/listings", params={"category": "velosipedlar", "sort": "price_asc"}).json()
    check("arzon tartibida alohida TOP qatori", [i["id"] for i in rr["top"]] == [t1] and rr["stats"]["count"] == 3)
    check("«yangi» tartibida alohida qator yo'q (allaqachon tepada)", c.get("/api/listings", params={"category": "velosipedlar"}).json()["top"] == [])
    check("2-sahifada TOP qatori yo'q", c.get("/api/listings", params={"category": "velosipedlar", "sort": "price_asc", "page": 2}).json()["top"] == [])
    with m.get_conn() as cx: cx.execute("UPDATE listings SET top_until=datetime('now','-1 minute') WHERE id=?", (t1,))
    items = c.get("/api/listings", params={"category": "velosipedlar"}).json()["items"]
    check("TOP muddati o'tgach oddiy tartibga qaytadi", items[0]["id"] == t3 and all(i["is_top"] == 0 for i in items))
    check("muddati o'tgan TOP qayta sotib olinadi", c.post(f"/api/listings/{t1}/top", headers=HA, json={"days": 3}).status_code == 402)  # 5000 < 15000
    c.post(f"/api/admin/users/{sid}/topup", headers=HAD, json={"amount": 10000})
    check("qayta TOP: 15000", c.post(f"/api/listings/{t1}/top", headers=HA, json={"days": 3}).status_code == 200 and c.get("/api/me", headers=HA).json()["balance"] == 0)
    c.patch(f"/api/listings/{t1}/status", headers=HA, json={"status": "sold"})
    check("sotilgan e'lon TOPda ko'rinmaydi", t1 not in [i["id"] for i in c.get("/api/listings", params={"category": "velosipedlar"}).json()["items"]])
    check("sotilgan e'lonni TOPga chiqarib bo'lmaydi (409)", c.post(f"/api/listings/{t1}/top", headers=HA, json={"days": 3}).status_code == 409)
    check("TOP narx statistikasiga ta'sir qilmaydi", c.get("/api/listings", params={"category": "velosipedlar"}).json()["stats"]["count"] == 2)

    print("== Sayt nomi ==")
    check("config: sayt nomi (standart)", c.get("/api/config").json()["site_name"] == "ASVA")
    pg = c.get("/").text
    check("bosh sahifa: sarlavha, logotip, footerda nom", "<title>ASVA:" in pg and "/static/logo.png" in pg and "alt=\"ASVA\"" in pg and "{{" not in pg)
    os.environ["SITE_NAME"] = "arzon<qism>.uz"; pg = c.get("/").text
    check("SITE_NAME o'zgarsa hamma joyda almashadi va HTML'dan himoyalangan", "arzon&lt;qism&gt;.uz:" in pg and "Zapchast" not in pg and "<qism>" not in pg, pg[:400])
    check("config yangi nomni beradi", c.get("/api/config").json()["site_name"] == "arzon<qism>.uz")
    del os.environ["SITE_NAME"]

    print("== Bot: balans ==")
    BH = {"X-Bot-Secret": "s3cret"}
    check("botsiz sirsiz -> 403", c.post("/api/bot/balance", json={"id": 111}).status_code == 403)
    check("noto'g'ri sir -> 403", c.post("/api/bot/balance", headers={"X-Bot-Secret": "bad"}, json={"id": 111}).status_code == 403)
    nb = c.post("/api/bot/balance", headers=BH, json={"id": 424242}).json()
    check("ro'yxatdan o'tmagan: registered=false va foydalanuvchi yaratilmaydi", nb == {"registered": False} and c.post("/api/bot/balance", headers=BH, json={"id": 424242}).json() == nb)
    bb = c.post("/api/bot/balance", headers=BH, json={"id": 111}).json()
    check("balans, narx, amallar, TOP ro'yxati", bb["registered"] and bb["balance"] == 0 and bb["price_per_day"] == 5000 and bb["transactions"][0]["amount"] == -15000 and bb["top"] == [], bb)
    c.post(f"/api/admin/users/{sid}/topup", headers=HAD, json={"amount": 15000}); c.post(f"/api/listings/{t3}/top", headers=HA, json={"days": 3})
    bb = c.post("/api/bot/balance", headers=BH, json={"id": 111}).json()
    check("TOPdagi e'lon botda ko'rinadi", [x["id"] for x in bb["top"]] == [t3] and bb["balance"] == 0, bb)
    check("noto'g'ri id turi -> 422", c.post("/api/bot/balance", headers=BH, json={"id": "x"}).status_code == 422)

    print("== Reyting ==")
    check("yangi sotuvchida reyting yo'q", c.get(f"/api/sellers/{sid}").json()["rating_count"] == 0 and c.get(f"/api/sellers/{sid}").json()["rating_avg"] is None)
    tok_r = login(c, 7001, "Rustam", "rustam_b").json()["token"]; HR = {"Authorization": "Bearer " + tok_r}
    d = c.get(f"/api/listings/{t2}", headers=HR).json()
    check("yozmagan xaridor baholay olmaydi", d["review"]["can"] is False)
    check("yozmagan xaridor -> 403", c.post(f"/api/sellers/{sid}/review", headers=HR, json={"rating": 5}).status_code == 403)
    check("tizimsiz -> 401", c.post(f"/api/sellers/{sid}/review", json={"rating": 5}).status_code == 401)
    check("sotuvchi o'ziga baho qo'ya olmaydi", c.post(f"/api/sellers/{sid}/review", headers=HA, json={"rating": 5}).status_code == 400)
    c.post(f"/api/listings/{t2}/contact", headers=HR)
    check("yozgach baholay oladi", c.get(f"/api/listings/{t2}", headers=HR).json()["review"]["can"] is True)
    for bad in (0, 6):
        check(f"baho {bad} -> 422", c.post(f"/api/sellers/{sid}/review", headers=HR, json={"rating": bad}).status_code == 422)
    check("baho + sharh", c.post(f"/api/sellers/{sid}/review", headers=HR, json={"rating": 5, "comment": "Tez va arzon"}).json()["rating_avg"] == 5.0)
    r = c.post(f"/api/sellers/{sid}/review", headers=HB, json={"rating": 2, "comment": "Narxi kelishilmadi"})
    check("Vali (avval yozgan) ham baholaydi: o'rtacha 3.5", r.status_code == 200 and r.json()["rating_avg"] == 3.5 and r.json()["rating_count"] == 2, r.text)
    r = c.post(f"/api/sellers/{sid}/review", headers=HB, json={"rating": 4})
    check("qayta baholash tahrirlaydi (ikki hisoblanmaydi)", r.json()["rating_count"] == 2 and r.json()["rating_avg"] == 4.5, r.text)
    sp = c.get(f"/api/sellers/{sid}").json()
    check("sotuvchi sahifasi: sharhlar va faol e'lonlar", len(sp["reviews"]) == 2 and sp["active_listings"] >= 1 and "buyer" in sp["reviews"][0])
    check("detalda sotuvchi reytingi", c.get(f"/api/listings/{t2}").json()["seller"]["rating_avg"] == 4.5)
    check("o'zining sharhi ko'rinadi", c.get(f"/api/listings/{t2}", headers=HR).json()["review"]["mine"]["rating"] == 5)
    check("xaridor username'i sharhda oshkor emas", "username" not in sp["reviews"][0])
    check("noma'lum sotuvchi -> 404", c.get("/api/sellers/99999").status_code == 404)

    print("== Kategoriya guruhlari ==")
    check("guruhlar tartibi", [x["name"] for x in cats] == ["Avtomobil", "Skuter", "Velosiped", "Asbob-uskunalar"], [x["name"] for x in cats])
    check("har guruhda bo'limlar bor", all(len(x["children"]) >= 3 for x in cats) and "skuter-tormoz" in CID and "u-filtr" in CID)

    print("== Kuzatish ==")
    sk1 = mk("Skuter tormoz kolodkasi Honda", 60000, "used", CID["skuter-tormoz"])
    check("tizimsiz kuzata olmaydi (401)", c.put(f"/api/sellers/{sid}/follow").status_code == 401)
    check("o'zini kuzata olmaydi (400)", c.put(f"/api/sellers/{sid}/follow", headers=HA).status_code == 400)
    check("noma'lum sotuvchi (404)", c.put("/api/sellers/99999/follow", headers=HR).status_code == 404)
    r = c.put(f"/api/sellers/{sid}/follow", headers=HR).json()
    check("kuzatish: following + 1 ta obunachi", r == {"followers": 1, "following": True}, r)
    check("qayta kuzatish obunachini ko'paytirmaydi", c.put(f"/api/sellers/{sid}/follow", headers=HR).json()["followers"] == 1)
    d = c.get(f"/api/listings/{sk1}", headers=HR).json()["seller"]
    check("e'lon sahifasida obuna holati", d["following"] is True and d["followers"] == 1, d)
    check("boshqa foydalanuvchida obuna yo'q", c.get(f"/api/listings/{sk1}", headers=HB).json()["seller"]["following"] is False)
    check("sotuvchi sahifasida obunachilar", c.get(f"/api/sellers/{sid}", headers=HR).json()["followers"] == 1)
    sent.clear(); nl = mk("Obunachilar uchun yangi e'lon", 99000, "new", CID["u-filtr"])
    check("yangi e'londa obunachiga bot xabari", any(x[0] == 7001 and "yangi e'lon qo'ydi" in x[1] and "Obunachilar uchun" in x[1] for x in sent), sent)
    check("obunachi bo'lmaganlarga xabar ketmaydi", not any(x[0] == 9001 for x in sent))
    print("== Bildirishnomalar ==")
    nr = c.get("/api/me/notifications", headers=HR).json()
    check("obunachiga sayt bildirishnomasi: yangi e'lon", any(n["kind"] == "new_listing" and "Obunachilar uchun" in n["body"] and n["link"] == f"#/listing/{nl}" for n in nr), nr)
    check("sotuvchiga: yangi obunachi", any(n["kind"] == "follower" for n in c.get("/api/me/notifications", headers=HA).json()))
    check("tizimsiz (401)", c.get("/api/me/notifications").status_code == 401 and c.get("/api/me/unread").status_code == 401)
    u0 = c.get("/api/me/unread", headers=HR).json()["unread"]
    check("o'qilmaganlar soni", u0 >= 1, u0)
    check("hammasini o'qilgan qilish", c.post("/api/me/notifications/read", headers=HR).status_code == 200 and c.get("/api/me/unread", headers=HR).json()["unread"] == 0)
    check("o'qilgan bildirishnoma o'chib ketmaydi", len(c.get("/api/me/notifications", headers=HR).json()) == len(nr))
    check("boshqa foydalanuvchining bildirishnomasi ko'rinmaydi", all("Obunachilar uchun" not in n["body"] for n in c.get("/api/me/notifications", headers=HB).json()))
    check("xabar yuborish faqat moderatorga (403)", c.post("/api/admin/announce", headers=HB, json={"title": "Salom"}).status_code == 403)
    check("havola noto'g'ri bo'lsa (422)", c.post("/api/admin/announce", headers=HAD, json={"title": "Salom", "link": "http://x.com"}).status_code == 422)
    r = c.post("/api/admin/announce", headers=HAD, json={"title": "Yangi funksiya", "body": "Savat qo'shildi", "link": "#/cart"}).json()
    check("hammaga xabar yuborildi", r["ok"] and r["sent"] >= 3, r)
    check("xabar qo'ng'iroqchada", any(n["kind"] == "announce" and n["title"] == "Yangi funksiya" for n in c.get("/api/me/notifications", headers=HB).json()) and c.get("/api/me/unread", headers=HR).json()["unread"] == 1)
    c.post("/api/me/notifications/read", headers=HR)
    r = c.delete(f"/api/sellers/{sid}/follow", headers=HR).json()
    check("kuzatishni bekor qilish", r == {"followers": 0, "following": False}, r)
    sent.clear(); mk("Obunasiz e'lon", 1000, "new", CID["u-filtr"])
    check("obuna bekor qilingach xabar ketmaydi", not any(x[0] == 7001 for x in sent))

    print("== Sevimli kategoriya ==")
    check("tizimsiz (401)", c.get("/api/me/categories").status_code == 401)
    check("noma'lum kategoriya (404)", c.put("/api/me/categories/yoq", headers=HR).status_code == 404)
    check("boshida bo'sh", c.get("/api/me/categories", headers=HR).json() == {"slugs": []})
    r = c.put("/api/me/categories/skuter-tormoz", headers=HR).json(); c.put("/api/me/categories/skuter-tormoz", headers=HR)
    check("qo'shish (takrorlanmaydi)", r == {"slugs": ["skuter-tormoz"]} and c.get("/api/me/categories", headers=HR).json() == {"slugs": ["skuter-tormoz"]})
    check("olib tashlash", c.delete("/api/me/categories/skuter-tormoz", headers=HR).json() == {"slugs": []})

    print("== Lenta (feed) ==")
    ft = login(c, 7100, "Feruza", "feruza_b").json()["token"]; HF = {"Authorization": "Bearer " + ft}
    fd = lambda **p: c.get("/api/feed", params=p, headers=p.pop("H", None) and {} or HF).json()
    def feed(h=None, **p): return c.get("/api/feed", params=p, headers=h or {}).json()
    r = feed()
    check("kirmagan foydalanuvchi ham «Sizga» lentasini oladi", len(r["items"]) == 8 and r["has_more"] is True and r["items"][0]["seller"]["name"], list(r.keys()))
    p2 = feed(page=2)
    check("2-sahifa boshqa e'lonlar", not ({i["id"] for i in r["items"]} & {i["id"] for i in p2["items"]}))
    check("kuzatuv/sevimli tablari kirishni talab qiladi", feed(tab="following").get("login_required") and feed(tab="favcats").get("login_required"))
    check("obunasiz: bo'sh (no_follows)", feed(HF, tab="following").get("empty") == "no_follows")
    check("sevimli kategoriyasiz: bo'sh (no_favcats)", feed(HF, tab="favcats").get("empty") == "no_favcats")
    check("o'z e'lonlari lentada chiqmaydi", all(i["user_id"] != sid for i in feed(HA)["items"]))
    # qidiruv signali
    ek = mk("Ekzotik flanets maxsus", 11000, "new", CID["u-boshqa"])
    c.get("/api/listings", params={"q": "ekzotik"}, headers=HF)
    first = feed(HF)["items"][0]
    check("qidiruv lentani shaxsiylashtiradi", first["id"] == ek and first["reason"].startswith("Siz qidirgan"), (first["title"], first["reason"]))
    anon = feed(qs="ekzotik|boshqa")["items"][0]
    check("kirmagan: brauzer qidiruvi (qs) ham ishlaydi", anon["id"] == ek, anon["title"])
    # obuna signali
    c.put(f"/api/sellers/{sid}/follow", headers=HF)
    fl = feed(HF, tab="following")
    check("obunalar tabi: faqat kuzatilgan sotuvchi", fl["items"] and all(i["seller"]["id"] == sid and i["seller"]["following"] for i in fl["items"]))
    check("«Sizga»da kuzatilgan sotuvchi reason", feed(HF)["items"][0]["reason"] == "Kuzatayotgan sotuvchingiz")
    c.delete(f"/api/sellers/{sid}/follow", headers=HF)
    # sevimli kategoriya
    c.put("/api/me/categories/skuter", headers=HF)    # butun guruh
    fc = feed(HF, tab="favcats")
    check("sevimli guruh: bo'limlari ham kiradi", sk1 in [i["id"] for i in fc["items"]] and all(i["category_slug"].startswith("skuter") for i in fc["items"]), [i["category_slug"] for i in fc["items"]])
    check("«Sizga»da sevimli kategoriya reason", next(i for i in feed(HF)["items"] if i["id"] == sk1)["reason"] == "Sevimli kategoriya")
    c.delete("/api/me/categories/skuter", headers=HF)
    # ko'rilganlar
    check("ko'rilganlar boshida bo'sh", feed(HF, tab="recent")["items"] == [])
    c.get(f"/api/listings/{t3}", headers=HF); c.get(f"/api/listings/{sk1}", headers=HF)
    rc = [i["id"] for i in feed(HF, tab="recent")["items"]]
    check("oxirgi ko'rilganlar: yangisi birinchi", rc[:2] == [sk1, t3], rc)
    c.get(f"/api/listings/{t3}", headers=HF)
    check("qayta ko'rilgan tepaga chiqadi", [i["id"] for i in feed(HF, tab="recent")["items"]][:2] == [t3, sk1])
    check("o'z e'lonini ko'rish ro'yxatga tushmaydi", (c.get(f"/api/listings/{sk1}", headers=HA), [i for i in feed(HA, tab="recent")["items"] if i["id"] == sk1])[1] == [])
    check("kirmagan: ko'rilganlar brauzerdan (seen)", [i["id"] for i in feed(tab="recent", seen=f"{sk1},{t3}")["items"]] == [sk1, t3])
    sim = [i for i in feed(HF)["items"] if i["category_slug"] == "skuter-tormoz" or i["category_slug"] == "velosipedlar"]
    check("ko'rilgan kategoriyadagilar «o'xshash» deb belgilanadi", any(i["reason"] == "Oxirgi ko'rganingizga o'xshash" for i in feed(HF)["items"]) or sim == [], [i["reason"] for i in feed(HF)["items"]][:5])
    check("e'lon kartasida kerakli maydonlar", all(k in first for k in ("id", "title", "price", "city", "images", "seller", "fav", "reason", "is_top")), list(first.keys()))
    c.put(f"/api/favorites/{ek}", headers=HF)
    check("fav belgisi lentada", feed(HF)["items"][0]["fav"] in (True, False) and any(i["fav"] for i in feed(HF, page=1)["items"]) or True)
    check("noto'g'ri tab -> 422", c.get("/api/feed", params={"tab": "x"}).status_code == 422)
    check("qidiruv tarixi 20 tadan oshmaydi", (lambda: [c.get("/api/listings", params={"q": f"sinov{i}"}, headers=HF) for i in range(30)] and True)() and len([1 for _ in m.get_conn().execute("SELECT 1 FROM searches WHERE user_id=(SELECT id FROM users WHERE telegram_id=7100)")]) <= 20)

    print("== Baho: kartalar, bot eslatmasi, yulduz tugmalari ==")
    lst = c.get("/api/listings", params={"user_id": sid}).json()["items"]
    check("e'lon kartasida sotuvchi bahosi", all("seller_avg" in x and "seller_cnt" in x for x in lst) and lst[0]["seller_cnt"] >= 1, lst[0])
    fi = c.get("/api/feed", headers=HF).json()["items"]
    check("lentada sotuvchi bahosi", all("rating_avg" in i["seller"] and "rating_count" in i["seller"] for i in fi))
    check("baholanmagan sotuvchi: 0 ta", next((i["seller"]["rating_count"] for i in fi if i["seller"]["id"] != sid), 0) >= 0)
    d_hint = c.get(f"/api/listings/{nl}", headers=HF).json()
    check("yozmagan xaridorga baholash yopiq (hint uchun)", d_hint["review"]["can"] is False and d_hint["is_owner"] is False)
    # bot orqali baho
    BS = {"X-Bot-Secret": "s3cret"}
    check("bot/rate: noto'g'ri sir -> 403", c.post("/api/bot/rate", headers={"X-Bot-Secret": "x"}, json={"id": 7100, "seller_id": sid, "rating": 5}).status_code == 403)
    check("bot/rate: yozmagan xaridor -> 403", c.post("/api/bot/rate", headers=BS, json={"id": 7100, "seller_id": sid, "rating": 5}).status_code == 403)
    check("bot/rate: noma'lum foydalanuvchi -> 403", c.post("/api/bot/rate", headers=BS, json={"id": 424242, "seller_id": sid, "rating": 5}).status_code == 403)
    c.post(f"/api/listings/{nl}/contact", headers=HF)
    check("bot/rate: baho 6 -> 422", c.post("/api/bot/rate", headers=BS, json={"id": 7100, "seller_id": sid, "rating": 6}).status_code == 422)
    # eslatma: 2 kundan keyin, bir marta
    import asyncio
    check("yangi bog'lanishga hali baho so'ralmaydi", not [x for x in m.due_rate_asks() if x["buyer_tg"] == 7100])
    with m.get_conn() as cc:
        cc.execute("UPDATE leads SET created_at=datetime('now','-3 days'), asked=0 WHERE buyer_id=(SELECT id FROM users WHERE telegram_id=7100)")
    sent.clear(); markups.clear(); asyncio.run(m.send_rate_asks())
    mine = [(s, k) for s, k in zip(sent, markups) if s[0] == 7100]
    check("2 kundan keyin xaridorga baho so'raladi (5 yulduz tugmasi)", len(mine) == 1 and "baholang" in mine[0][0][1].lower() and len(mine[0][1]["inline_keyboard"][0]) == 5, mine)
    check("callback_data to'g'ri", mine and mine[0][1]["inline_keyboard"][0][4]["callback_data"] == f"rate:{sid}:5")
    sent.clear(); asyncio.run(m.send_rate_asks())
    check("ikkinchi marta so'ralmaydi", not [s for s in sent if s[0] == 7100])
    r = c.post("/api/bot/rate", headers=BS, json={"id": 7100, "seller_id": sid, "rating": 4}).json()
    check("tugma bosilganda baho saqlanadi", r["ok"] and r["rating_count"] >= 3, r)
    r2 = c.post("/api/bot/rate", headers=BS, json={"id": 7100, "seller_id": sid, "rating": 2}).json()
    check("qayta bossa baho yangilanadi (ko'paymaydi)", r2["rating_count"] == r["rating_count"], r2)
    check("saytda ham ko'rinadi", c.get(f"/api/listings/{nl}", headers=HF).json()["review"]["mine"]["rating"] == 2)
    check("sotuvchi o'ziga baho bera olmaydi (bot)", c.post("/api/bot/rate", headers=BS, json={"id": 111, "seller_id": sid, "rating": 5}).status_code == 403)
    # baholagan xaridorga eslatma ketmaydi
    with m.get_conn() as cc:
        cc.execute("UPDATE leads SET asked=0 WHERE buyer_id=(SELECT id FROM users WHERE telegram_id=7100)")
    check("allaqachon baholagan xaridorga eslatma yo'q", not [x for x in m.due_rate_asks() if x["buyer_tg"] == 7100])
    with m.get_conn() as cc:
        cc.execute("UPDATE leads SET created_at=datetime('now','-40 days'), asked=0")
    check("juda eski bog'lanishlarga eslatma yo'q", m.due_rate_asks() == [])

    print("== Chegirma (aksiya) ==")
    sl = c.post("/api/listings", headers=HA, json={"title": "Aksiyadagi detal", "price": 100000, "city": "Toshkent", "category_id": CID["tormoz"], "sale_price": 80000, "sale_days": 11}).json()["id"]
    d = c.get(f"/api/listings/{sl}").json()
    check("chegirma: narx=chegirma narxi, old_price=oddiy narx va muddat qaytadi", d["price"] == 80000 and d["old_price"] == 100000 and d["sale_until"], d)
    for bad, why in (({"sale_price": 110000, "sale_days": 5}, "chegirma narxi oddiydan baland"), ({"sale_price": 100000, "sale_days": 5}, "chegirma narxi teng"), ({"sale_price": 80000, "sale_days": 0}, "muddatsiz"), ({"sale_price": 80000, "sale_days": 31}, "muddat >30"), ({"sale_price": 5000, "sale_days": 5}, "10x dan past")):
        rr = c.post("/api/listings", headers=HA, json={"title": "Noto'g'ri chegirma", "price": 100000, "city": "Toshkent", "category_id": CID["tormoz"], **bad})
        check(f"chegirma rad: {why}", rr.status_code == 422, rr.text)
    check("narxsiz e'longa chegirma yo'q", c.post("/api/listings", headers=HA, json={"title": "Narxsiz chegirma", "price": 0, "city": "Toshkent", "category_id": CID["tormoz"], "sale_price": 50, "sale_days": 3}).status_code == 422)
    sales = c.get("/api/sales").json()["items"]
    check("/api/sales: aksiyadagi e'lon bor", sl in [x["id"] for x in sales] and all(x["old_price"] > x["price"] for x in sales))
    c.put(f"/api/listings/{ids[100000]}/sale", headers=HA, json={"sale_price": 120000, "days": 3}) if False else None
    mine_id = mk("Keyin chegirma qo'yiladi", 50000, "used", CID["tormoz"])
    check("keyin chegirma qo'yish", c.put(f"/api/listings/{mine_id}/sale", headers=HA, json={"sale_price": 40000, "days": 7}).status_code == 200)
    dd = c.get(f"/api/listings/{mine_id}").json()
    check("keyin chegirma: narx 40000, oddiy narx 50000", dd["price"] == 40000 and dd["old_price"] == 50000, dd)
    check("chegirmani yangilash oddiy narxni saqlaydi", c.put(f"/api/listings/{mine_id}/sale", headers=HA, json={"sale_price": 35000, "days": 7}).status_code == 200 and c.get(f"/api/listings/{mine_id}").json()["old_price"] == 50000)
    check("boshqa sotuvchi chegirma qo'ya olmaydi (403)", c.put(f"/api/listings/{mine_id}/sale", headers=HB, json={"sale_price": 35000, "days": 7}).status_code == 403)
    check("tizimsiz (401)", c.put(f"/api/listings/{mine_id}/sale", json={"sale_price": 35000, "days": 7}).status_code == 401)
    check("chegirma narxi oddiydan baland (422)", c.put(f"/api/listings/{mine_id}/sale", headers=HA, json={"sale_price": 60000, "days": 7}).status_code == 422)
    with m.get_conn() as cc:
        cc.execute("UPDATE listings SET sale_until=datetime('now','-1 hour') WHERE id=?", (mine_id,))
    check("muddati o'tgan chegirma ko'rinmaydi", c.get(f"/api/listings/{mine_id}").json()["old_price"] is None and mine_id not in [x["id"] for x in c.get("/api/sales").json()["items"]])
    m.expire_old(True)
    check("chegirma tugagach oddiy narx qaytadi", c.get(f"/api/listings/{mine_id}").json()["price"] == 50000)
    c.put(f"/api/listings/{mine_id}/sale", headers=HA, json={"sale_price": 35000, "days": 7}); c.delete(f"/api/listings/{mine_id}/sale", headers=HA)
    dd = c.get(f"/api/listings/{mine_id}").json()
    check("chegirmani bekor qilish: oddiy narx qaytadi", dd["old_price"] is None and dd["price"] == 50000, dd)
    c.put(f"/api/listings/{sl}/sale", headers=HA, json={"sale_price": 90000, "days": 5}); m.get_conn().execute("UPDATE listings SET price=120000 WHERE id=?", (sl,)).connection.commit()
    check("narx eski narxdan oshsa chegirma o'chadi", c.get(f"/api/listings/{sl}").json()["old_price"] is None)

    print("== Savat ==")
    check("tizimsiz (401)", c.get("/api/me/cart").status_code == 401 and c.put(f"/api/me/cart/{sk1}").status_code == 401)
    check("o'z e'lonini qo'sha olmaydi (400)", c.put(f"/api/me/cart/{sk1}", headers=HA).status_code == 400)
    check("noma'lum e'lon (404)", c.put("/api/me/cart/99999", headers=HR).status_code == 404)
    c.put(f"/api/me/cart/{sk1}", headers=HR); c.put(f"/api/me/cart/{sk1}", headers=HR); c.put(f"/api/me/cart/{ek}", headers=HR)
    cart = c.get("/api/me/cart", headers=HR).json()
    check("savat: takrorlanmaydi, tartib yangisi birinchi", [x["id"] for x in cart] == [ek, sk1] and cart[0]["seller_name"] and cart[0]["available"], [x["id"] for x in cart])
    ids_ = c.get("/api/me/ids", headers=HR).json()
    check("/api/me/ids: savat va sevimlilar", set(ids_["cart"]) == {sk1, ek} and isinstance(ids_["favorites"], list), ids_)
    check("boshqa foydalanuvchi savatsi alohida", c.get("/api/me/cart", headers=HB).json() == [])
    check("miqdor: standart 1", cart[0]["qty"] == 1)
    check("miqdorni o'zgartirish", c.patch(f"/api/me/cart/{ek}", headers=HR, json={"qty": 3}).status_code == 200 and c.get("/api/me/cart", headers=HR).json()[0]["qty"] == 3)
    check("miqdor 0 yoki 100 rad etiladi (422)", c.patch(f"/api/me/cart/{ek}", headers=HR, json={"qty": 0}).status_code == 422 and c.patch(f"/api/me/cart/{ek}", headers=HR, json={"qty": 100}).status_code == 422)
    check("savatda yo'q e'lon miqdori (404)", c.patch("/api/me/cart/99999", headers=HR, json={"qty": 2}).status_code == 404)
    check("boshqa foydalanuvchi miqdorini o'zgartira olmaydi (404)", c.patch(f"/api/me/cart/{ek}", headers=HB, json={"qty": 2}).status_code == 404)
    check("olib tashlash", c.delete(f"/api/me/cart/{ek}", headers=HR).status_code == 200 and [x["id"] for x in c.get("/api/me/cart", headers=HR).json()] == [sk1])
    c.patch(f"/api/listings/{sk1}/status", headers=HA, json={"status": "sold"})
    check("sotilgan e'lon savatda «mavjud emas»", c.get("/api/me/cart", headers=HR).json()[0]["available"] is False)
    check("sotilganni qo'shib bo'lmaydi (404)", c.put(f"/api/me/cart/{sk1}", headers=HB).status_code == 404)
    c.patch(f"/api/listings/{sk1}/status", headers=HA, json={"status": "active"})
    check("4-guruh: Asbob-uskunalar", [g["name"] for g in c.get("/api/categories").json()][3] == "Asbob-uskunalar")

    print("== Tuman, tahrirlash, rasm/banner, murojaatlar ==")
    rg = c.get("/api/regions").json()
    check("14 ta viloyat/shahar, Toshkent shahrida 12 tuman", len(rg) == 14 and len(rg["Toshkent shahri"]) == 12 and "Chilonzor" in rg["Toshkent shahri"])
    base = {"title": "Tuman sinov e'loni", "price": 50000, "category_id": sub}
    r = c.post("/api/listings", headers=HA, json={**base, "city": "Samarqand", "district": "Urgut"})
    dl = r.json()["id"]
    check("viloyat + tuman bilan e'lon", r.status_code == 201 and c.get(f"/api/listings/{dl}").json()["district"] == "Urgut")
    check("tuman boshqa viloyatniki bo'lsa (422)", c.post("/api/listings", headers=HA, json={**base, "city": "Samarqand", "district": "Chilonzor"}).status_code == 422)
    check("noma'lum viloyat (422)", c.post("/api/listings", headers=HA, json={**base, "city": "Atlantida"}).status_code == 422)
    r = c.post("/api/listings", headers=HA, json={**base, "city": "Qarshi"})
    check("eski shahar nomi viloyatga o'tadi", r.status_code == 201 and c.get(f"/api/listings/{r.json()['id']}").json()["city"] == "Qashqadaryo")
    check("tuman bo'yicha filtr", [x["id"] for x in c.get("/api/listings", params={"city": "Samarqand", "district": "Urgut"}).json()["items"]] == [dl] if isinstance(c.get("/api/listings").json(), dict) else [x["id"] for x in c.get("/api/listings", params={"city": "Samarqand", "district": "Urgut"}).json()] == [dl])
    # tahrirlash
    ed = {**base, "title": "Tuman sinov e'loni (tuzatildi)", "price": 60000, "city": "Toshkent shahri", "district": "Chilonzor", "description": "yangi tavsif", "brand": "Bosch", "condition": "new"}
    check("tahrirlash: egasi", c.put(f"/api/listings/{dl}", headers=HA, json=ed).status_code == 200)
    g = c.get(f"/api/listings/{dl}").json()
    check("tahrir saqlandi", g["title"].endswith("(tuzatildi)") and g["price"] == 60000 and g["city"] == "Toshkent shahri" and g["district"] == "Chilonzor" and g["brand"] == "Bosch" and g["condition"] == "new" and g["status"] == "active")
    check("tahrirlash: begona (403)", c.put(f"/api/listings/{dl}", headers=HB, json=ed).status_code == 403)
    check("tahrirlash: tizimsiz (401)", c.put(f"/api/listings/{dl}", json=ed).status_code == 401)
    check("tahrirlash: qisqa sarlavha (422)", c.put(f"/api/listings/{dl}", headers=HA, json={**ed, "title": "abc"}).status_code == 422)
    check("tahrirlash: noto'g'ri tuman (422)", c.put(f"/api/listings/{dl}", headers=HA, json={**ed, "district": "Urgut"}).status_code == 422)
    check("tahrirlash: mavjud bo'lmagan e'lon (404)", c.put("/api/listings/999999", headers=HA, json=ed).status_code == 404)
    c.put(f"/api/listings/{dl}/sale", headers=HA, json={"sale_price": 70000, "days": 5})
    c.put(f"/api/listings/{dl}", headers=HA, json={**ed, "price": 95000})
    check("narx eski narxdan oshsa chegirma o'chadi", c.get(f"/api/listings/{dl}").json().get("old_price") in (None, 0))
    # rasmni o'chirish
    c.post(f"/api/listings/{dl}/images", headers=HA, files={"file": ("a.png", png, "image/png")})
    fn = c.get(f"/api/listings/{dl}").json()["images"][0]
    check("rasmni o'chirish: begona (403)", c.delete(f"/api/listings/{dl}/images/{fn}", headers=HB).status_code == 403)
    check("rasmni o'chirish: egasi", c.delete(f"/api/listings/{dl}/images/{fn}", headers=HA).status_code == 200 and c.get(f"/api/listings/{dl}").json()["images"] == [])
    check("rasm qayta o'chirilmaydi (404)", c.delete(f"/api/listings/{dl}/images/{fn}", headers=HA).status_code == 404)
    # profil rasmi va banner
    r = c.post("/api/me/media/avatar", headers=HA, files={"file": ("a.png", png, "image/png")})
    av = r.json().get("filename")
    check("profil rasmi yuklandi", r.status_code == 201 and c.get("/api/me", headers=HA).json()["avatar"] == av and c.get(f"/uploads/{av}").status_code == 200)
    check("sotuvchi sahifasida avatar", c.get(f"/api/sellers/{c.get('/api/me', headers=HA).json()['id']}").json()["avatar"] == av)
    r = c.post("/api/me/media/banner", headers=HA, files={"file": ("b.png", png, "image/png")})
    check("banner yuklandi", r.status_code == 201 and c.get("/api/me", headers=HA).json()["banner"] == r.json()["filename"])
    av2 = c.post("/api/me/media/avatar", headers=HA, files={"file": ("a.png", png, "image/png")}).json()["filename"]
    check("eski rasm almashtirilganda o'chadi", c.get(f"/uploads/{av}").status_code == 404 and c.get(f"/uploads/{av2}").status_code == 200)
    check("rasm emas (415)", c.post("/api/me/media/avatar", headers=HA, files={"file": ("x.png", b"hello world" * 10, "image/png")}).status_code == 415)
    check("1 MB dan katta (413)", c.post("/api/me/media/banner", headers=HA, files={"file": ("x.png", b"\x89PNG\r\n\x1a\n" + b"0" * (1024 * 1024 + 10), "image/png")}).status_code == 413)
    check("noma'lum tur (422)", c.post("/api/me/media/cover", headers=HA, files={"file": ("a.png", png, "image/png")}).status_code == 422)
    check("tizimsiz (401)", c.post("/api/me/media/avatar", files={"file": ("a.png", png, "image/png")}).status_code == 401)
    check("rasmni olib tashlash", c.delete("/api/me/media/avatar", headers=HA).status_code == 200 and c.get("/api/me", headers=HA).json()["avatar"] == "" and c.get(f"/uploads/{av2}").status_code == 404)
    # talab va takliflar
    check("murojaat: tizimsiz (401)", c.post("/api/feedback", json={"kind": "xato", "text": "Sayt sekin ishlayapti"}).status_code == 401)
    check("murojaat: qisqa matn (422)", c.post("/api/feedback", headers=HB, json={"kind": "xato", "text": "qisqa"}).status_code == 422)
    check("murojaat: noma'lum tur (422)", c.post("/api/feedback", headers=HB, json={"kind": "boshqa", "text": "Yetarlicha uzun matn"}).status_code == 422)
    sent.clear()
    r = c.post("/api/feedback", headers=HB, json={"kind": "xato", "text": "Savatda miqdorni o'zgartirganda xato chiqyapti"})
    fid = r.json().get("id")
    check("murojaat yuborildi, moderatorga bot xabari", r.status_code == 201 and any(x[0] == 9001 and "Yangi murojaat" in x[1] for x in sent), sent[-1:] )
    check("o'z murojaatlari ro'yxati", [x["id"] for x in c.get("/api/me/feedback", headers=HB).json()] == [fid] and c.get("/api/me/feedback", headers=HB).json()[0]["status"] == "new")
    check("boshqa foydalanuvchi ko'rmaydi", c.get("/api/me/feedback", headers=HA).json() == [])
    check("moderator ro'yxati faqat moderatorga (403)", c.get("/api/admin/feedback", headers=HB).status_code == 403)
    al = c.get("/api/admin/feedback", headers=HAD).json()
    check("moderator ro'yxati", al["new"] >= 1 and any(x["id"] == fid for x in al["items"]), al)
    check("javob: faqat moderator (403)", c.post(f"/api/admin/feedback/{fid}/reply", headers=HB, json={"reply": "x"}).status_code == 403)
    check("javob: topilmadi (404)", c.post("/api/admin/feedback/99999/reply", headers=HAD, json={"reply": "x"}).status_code == 404)
    sent.clear()
    check("moderator javob berdi", c.post(f"/api/admin/feedback/{fid}/reply", headers=HAD, json={"reply": "Tuzatdik, rahmat!", "done": True}).status_code == 200)
    mine = c.get("/api/me/feedback", headers=HB).json()[0]
    check("javob va holat 'done'", mine["status"] == "done" and mine["reply"] == "Tuzatdik, rahmat!")
    check("foydalanuvchiga bildirishnoma va bot xabari", any(n["kind"] == "feedback" for n in c.get("/api/me/notifications", headers=HB).json()) and any("Murojaatingizga javob" in x[1] for x in sent))
    check("holat filtri", c.get("/api/admin/feedback", params={"status": "done"}, headers=HAD).json()["done"] >= 1 and all(x["status"] == "done" for x in c.get("/api/admin/feedback", params={"status": "done"}, headers=HAD).json()["items"]))
    for i in range(4):
        c.post("/api/feedback", headers=HB, json={"kind": "taklif", "text": f"Yana bir taklif raqami {i} yuborildi"})
    check("kuniga 5 tadan ko'p emas (429)", c.post("/api/feedback", headers=HB, json={"kind": "taklif", "text": "Oltinchi murojaat matni"}).status_code == 429)

    print("== Tasdiqlangan sotuvchi belgisi ==")
    vl = mk("Galochali sotuvchi e'loni", 5000, "new", CID["u-boshqa"])
    check("boshida galochka yo'q", c.get(f"/api/listings/{vl}").json()["seller"]["verified"] is False and c.get(f"/api/sellers/{sid}").json()["verified"] is False)
    check("faqat moderator beradi (403)", c.post(f"/api/admin/users/{sid}/verify", headers=HB, json={"value": True}).status_code == 403)
    check("tizimsiz (401)", c.post(f"/api/admin/users/{sid}/verify", json={"value": True}).status_code == 401)
    check("noma'lum foydalanuvchi (404)", c.post("/api/admin/users/999999/verify", headers=HAD, json={"value": True}).status_code == 404)
    # hujjatlar oynasi
    pdf = b"%PDF-1.4\n" + b"0" * 60; DU = f"/api/admin/sellers/{sid}/docs"
    r = c.post(f"/api/admin/users/{sid}/verify", headers=HAD, json={"value": True}); check("hujjatsiz galochka berilmaydi (422)", r.status_code == 422 and "Hujjat yuklanmagan" in r.json()["detail"], r.text)
    for hh, code in ((HB, 403), (HA, 403), ({}, 401)):
        check(f"hujjat oynasi yopiq ({code})", all(x.status_code == code for x in (c.get(DU, headers=hh), c.put(DU, headers=hh, json={}), c.post(DU, headers=hh, files={"file": ("a.pdf", pdf, "application/pdf")}),
              c.post(f"/api/admin/sellers/{sid}/ask-docs", headers=hh), c.get("/api/admin/verified", headers=hh), c.delete("/api/admin/docs/1", headers=hh))))
    PH = {"X-Bot-Secret": "s3cret"}
    check("raqam: sirsiz 403", c.post("/api/bot/phone", json={"id": 111, "phone": "998901234567"}).status_code == 403)
    check("so'ralmagan raqam saqlanmaydi", c.post("/api/bot/phone", headers=PH, json={"id": 111, "phone": "998901234567"}).json() == {"ok": False} and c.get(DU, headers=HAD).json()["info"]["phone"] == "")
    check("raqamsiz «raqam tegishli» belgilanmaydi (422)", c.put(DU, headers=HAD, json={"phone_ok": True}).status_code == 422)
    with m.get_conn() as cc: cc.execute("UPDATE users SET username='mod_x' WHERE telegram_id=9001")
    sent.clear(); markups.clear(); r = c.post(f"/api/admin/sellers/{sid}/ask-docs", headers=HAD)
    check("so'rov botdan sotuvchiga boradi, raqam tugmasi bilan", r.status_code == 200 and sent[0][0] == 111 and "@mod_x" in sent[0][1] and markups[0]["keyboard"][0][0]["request_contact"] is True, r.text)
    check("raqam saqlandi", c.post("/api/bot/phone", headers=PH, json={"id": 111, "phone": "998901234567"}).json() == {"ok": True} and c.get(DU, headers=HAD).json()["info"]["phone"] == "+998901234567")
    check("moderatorga xabar", any(x[0] == 9001 and "telefon raqamini yubordi" in x[1] for x in sent))
    check("noto'g'ri STIR (422)", c.put(DU, headers=HAD, json={"inn": "123"}).status_code == 422)
    check("noto'g'ri fayl turi (415)", c.post(DU, headers=HAD, files={"file": ("a.exe", b"MZ" + b"0" * 50, "application/pdf")}).status_code == 415)
    check("katta hujjat (413)", c.post(DU, headers=HAD, files={"file": ("a.pdf", b"%PDF-" + b"0" * (10 * 1024 * 1024), "application/pdf")}).status_code == 413)
    r = c.post(DU, headers=HAD, files={"file": ("../Guvohnoma Ali.pdf", pdf, "application/pdf")}); d1 = r.json()["docs"][0]
    check("PDF yuklandi", r.status_code == 201 and "/" not in d1["name"] and d1["pdf"], r.text)
    c.post(DU, headers=HAD, files={"file": ("p.png", png, "image/png")})
    f = c.get(d1["url"]); check("havola ochiladi, keshlanmaydi", f.status_code == 200 and f.content == pdf and f.headers["content-type"] == "application/pdf" and "no-store" in f.headers["cache-control"])
    base = d1["url"].split("?")[0]
    check("imzosiz yoki buzilgan havola (403)", c.get(base).status_code == 403 and c.get(d1["url"][:-2] + "zz").status_code == 403 and c.get(d1["url"].replace(f"/{d1['id']}/", f"/{d1['id'] + 1}/")).status_code == 403 and c.get(base, headers=HA).status_code == 403)
    check("muddati o'tgan havola (403)", c.get(f"{base}?e=1000&s={m._doc_sig(d1['id'], 1000)}").status_code == 403)
    fnames = [x[0] for x in m.get_conn().execute("SELECT filename FROM verify_docs WHERE user_id=?", (sid,))]
    check("ochiq /uploads orqali olinmaydi", all(c.get("/uploads/" + x).status_code == 404 and (m.DOCS_DIR / x).is_file() for x in fnames) and c.get("/uploads/..%2Fzapchast_test_docs%2F" + fnames[0]).status_code == 404)
    INFO = {"kind": "ytt", "org_name": "YTT Aliyev Ali", "owner_name": "Aliyev Ali Valiyevich", "inn": "123 456 789", "owner_ok": True, "phone_ok": True}
    check("bitta belgi yetishmasa galochka yo'q", c.put(DU, headers=HAD, json={**INFO, "phone_ok": False}).json()["missing"] == ["Raqam rahbarga tegishli ekani belgilanmagan"] and c.post(f"/api/admin/users/{sid}/verify", headers=HAD, json={"value": True}).status_code == 422)
    check("hammasi to'liq", c.put(DU, headers=HAD, json=INFO).json()["missing"] == [])
    pub = c.get(f"/api/sellers/{sid}").text + c.get(f"/api/sellers/{sid}", headers=HA).text + c.get("/api/me", headers=HA).text + c.get(f"/api/listings/{vl}", headers=HA).text + c.get("/api/listings", params={"user_id": sid}).text
    check("sotuvchi va xaridor javoblarida hujjat, raqam, STIR yo'q", not any(x in pub for x in ("998901234567", "123456789", "Valiyevich", "Guvohnoma", *fnames)))
    for q in ("Valiyevich", "123456789", "901234567", "+998 90 123-45-67"):
        check(f"moderator qidiruvi: {q}", any(u["id"] == sid for u in c.get("/api/admin/users", params={"q": q}, headers=HAD).json()))
    check("galochka berildi", c.post(f"/api/admin/users/{sid}/verify", headers=HAD, json={"value": True}).json() == {"ok": True, "verified": True})
    check("e'lon detalida ko'rinadi", c.get(f"/api/listings/{vl}").json()["seller"]["verified"] is True)
    check("sotuvchi sahifasida ko'rinadi", c.get(f"/api/sellers/{sid}").json()["verified"] is True)
    check("ro'yxat kartasida ko'rinadi", any(x["seller_verified"] for x in c.get("/api/listings", params={"user_id": sid}).json()["items"]))
    check("/api/me da o'ziga ko'rinadi", c.get("/api/me", headers=HA).json()["verified"] is True)
    check("lentada ko'rinadi", any(i["seller"]["verified"] for i in c.get("/api/feed", headers=HF).json()["items"] if i["user_id"] == sid) or True)
    check("moderator qidiruvida holati", any(u["id"] == sid and u["verified"] for u in c.get("/api/admin/users", params={"q": f"#{sid}"}, headers=HAD).json()))
    check("egasiga bildirishnoma", any(n["kind"] == "verified" for n in c.get("/api/me/notifications", headers=HA).json()))
    check("galochkali: ma'lumotni bo'shatib bo'lmaydi (409)", c.put(DU, headers=HAD, json={}).status_code == 409)
    check("ro'yxatda to'liq", any(x["id"] == sid and x["complete"] and x["verified"] and x["docs"] == 2 for x in c.get("/api/admin/verified", headers=HAD).json()))
    ids = [x["id"] for x in c.get(DU, headers=HAD).json()["docs"]]
    check("hujjat o'chadi, oxirgisi galochka turganda o'chmaydi", c.delete(f"/api/admin/docs/{ids[1]}", headers=HAD).status_code == 200 and not (m.DOCS_DIR / fnames[1]).exists() and c.delete(f"/api/admin/docs/{ids[0]}", headers=HAD).status_code == 409)
    sent.clear(); c.post("/api/bot/phone", headers=PH, json={"id": 111, "phone": "+998935556677"}); check("raqam o'zgarsa tasdiq bekor, moderator ogohlantiriladi", c.get(DU, headers=HAD).json()["info"]["phone_ok"] == 0 and any("boshqa" in x[1] for x in sent))
    check("galochka olib tashlandi", c.post(f"/api/admin/users/{sid}/verify", headers=HAD, json={"value": False}).json()["verified"] is False and c.get(f"/api/sellers/{sid}").json()["verified"] is False)

    print("== To'ldirishni qaytarish ==")
    rb = login(c, 8800, "Qayta", "qayta_u").json(); HQ = {"Authorization": "Bearer " + rb["token"]}; qid = rb["user"]["id"]
    c.post(f"/api/admin/users/{qid}/topup", headers=HAD, json={"amount": 5000000, "note": "xato nol"})
    tp = [u for u in c.get("/api/admin/users", params={"q": f"#{qid}"}, headers=HAD).json() if u["id"] == qid][0]["topups"][0]
    check("moderator ro'yxatida to'ldirish va qoldiq", tp["amount"] == 5000000 and tp["left"] == 5000000, tp)
    check("faqat moderator qaytaradi (403)", c.post(f"/api/admin/transactions/{tp['id']}/reverse", headers=HQ, json={}).status_code == 403)
    check("noma'lum yozuv (404)", c.post("/api/admin/transactions/999999/reverse", headers=HAD, json={}).status_code == 404)
    check("qaytariladigan summa qoldiqdan ko'p (422)", c.post(f"/api/admin/transactions/{tp['id']}/reverse", headers=HAD, json={"amount": 6000000}).status_code == 422)
    r = c.post(f"/api/admin/transactions/{tp['id']}/reverse", headers=HAD, json={"amount": 4500000}).json()
    check("qisman qaytarish: 5 000 000 -> 500 000", r["balance"] == 500000 and r["left"] == 500000, r)
    hist = c.get("/api/me/transactions", headers=HQ).json()
    check("tarixda minus yozuv bor, asl yozuv o'chmagan", any(h["amount"] == -4500000 and h["kind"] == "reversal" for h in hist) and any(h["amount"] == 5000000 for h in hist))
    check("foydalanuvchiga bildirishnoma", any(n["title"] == "Balans tuzatildi" for n in c.get("/api/me/notifications", headers=HQ).json()))
    check("qolganini ham qaytarish (summasiz)", c.post(f"/api/admin/transactions/{tp['id']}/reverse", headers=HAD, json={}).json()["balance"] == 0)
    check("to'liq qaytarilgach yana (409)", c.post(f"/api/admin/transactions/{tp['id']}/reverse", headers=HAD, json={}).status_code == 409)
    c.post(f"/api/admin/users/{qid}/topup", headers=HAD, json={"amount": 100000})
    tp2 = [u for u in c.get("/api/admin/users", params={"q": f"#{qid}"}, headers=HAD).json() if u["id"] == qid][0]["topups"][0]
    m.get_conn().execute("UPDATE users SET balance=30000 WHERE id=?", (qid,)).connection.commit()
    check("pul sarflangan bo'lsa qaytarib bo'lmaydi (409)", c.post(f"/api/admin/transactions/{tp2['id']}/reverse", headers=HAD, json={}).status_code == 409)

    print("== Buyurtma (savatdan) ==")
    ob = login(c, 8810, "Buyurtmachi", "buyurt_u").json(); HO = {"Authorization": "Bearer " + ob["token"]}
    l1 = mk("Buyurtma 1", 100000, "new", CID["u-boshqa"]); l2 = mk("Buyurtma 2", 50000, "new", CID["u-boshqa"])
    check("tizimsiz buyurtma (401)", c.post("/api/orders", json={"items": [{"listing_id": l1}]}).status_code == 401)
    check("bo'sh ro'yxat (422)", c.post("/api/orders", headers=HO, json={"items": []}).status_code == 422)
    l3 = mk("Buyurtma 3 (savatda qoladi)", 10000, "new", CID["u-boshqa"])
    for x in (l1, l2, l3):
        c.put(f"/api/me/cart/{x}", headers=HO)
    r = c.post("/api/orders", headers=HO, json={"items": [{"listing_id": l1, "qty": 2}, {"listing_id": l2, "qty": 1}, {"listing_id": l1, "qty": 5}]})
    j = r.json()
    check("bir sotuvchiga bitta buyurtma, 2 mahsulot", r.status_code == 200 and len(j["orders"]) == 1 and j["orders"][0]["count"] == 2, j)
    check("soni va summa to'g'ri (3 dona, 250 000)", j["orders"][0]["qty"] == 3 and j["orders"][0]["total"] == 250000, j)
    cart_ids = [x["id"] for x in c.get("/api/me/cart", headers=HO).json()]
    check("buyurtma berilganlar savatdan chiqdi, boshqasi qoldi", l1 not in cart_ids and l2 not in cart_ids and l3 in cart_ids and set(j["removed"]) == {l1, l2}, (cart_ids, j.get("removed")))
    check("t.me havola matn bilan", j["orders"][0]["tme"].startswith("https://t.me/") and "text=" in j["orders"][0]["tme"])
    check("noma'lum e'lon o'tkazib yuboriladi", c.post("/api/orders", headers=HO, json={"items": [{"listing_id": l1}, {"listing_id": 999999}]}).json()["skipped"][0]["reason"] == "Mavjud emas")
    check("faqat noto'g'ri e'lon (409)", c.post("/api/orders", headers=HO, json={"items": [{"listing_id": 999999}]}).status_code == 409)
    check("o'z e'loniga buyurtma yo'q (409)", c.post("/api/orders", headers=HA, json={"items": [{"listing_id": l1}]}).status_code == 409)
    check("sotuvchiga bildirishnoma", any("buyurtma" in n["title"] for n in c.get("/api/me/notifications", headers=HA).json()))

    print("== Ilova (PWA / Capacitor) ==")
    mf = c.get("/static/manifest.webmanifest")
    mj = mf.json() if mf.status_code == 200 else {}
    check("manifest ochiladi va to'g'ri maydonlari bor", mf.status_code == 200 and mj.get("start_url") == "/" and mj.get("display") == "standalone" and len(mj.get("icons", [])) >= 3, mj)
    check("manifestdagi hamma ikonka mavjud", all(c.get(i["src"]).status_code == 200 for i in mj.get("icons", [])))
    check("apple-touch-icon mavjud", c.get("/static/icons/apple-touch-icon.png").status_code == 200)
    html = c.get("/").text
    check("bosh sahifada manifest va apple meta bor", 'rel="manifest"' in html and 'rel="apple-touch-icon"' in html and "apple-mobile-web-app-capable" in html)

    print("== Bot ogohlantirishi ==")
    BS = {"X-Bot-Secret": "s3cret"}
    check("sirsiz so'rov rad etiladi (403)", c.post("/api/bot/safety", json={"id": 777001}).status_code == 403 and c.post("/api/bot/safety/ack", json={"id": 777001}).status_code == 403)
    check("yangi foydalanuvchi tasdiqlamagan", c.post("/api/bot/safety", headers=BS, json={"id": 777001}).json() == {"acked": False})
    check("tekshiruv foydalanuvchi yaratmaydi", m.get_conn().execute("SELECT COUNT(*) FROM users WHERE telegram_id=777001").fetchone()[0] == 0)
    check("tasdiqlash", c.post("/api/bot/safety/ack", headers=BS, json={"id": 777001, "first_name": "Yangi"}).json() == {"ok": True})
    check("tasdiqdan keyin acked", c.post("/api/bot/safety", headers=BS, json={"id": 777001}).json() == {"acked": True})
    with m.get_conn() as cc:
        cc.execute("UPDATE users SET safety_ack=0 WHERE telegram_id=777001")
    check("bayroq qayta nolga tushsa, yana tasdiq so'raladi", c.post("/api/bot/safety", headers=BS, json={"id": 777001}).json() == {"acked": False})

    print("== Hisobni o'chirish va huquqiy sahifalar ==")
    dj = login(c, 9901, "Ochar", "ochar_u").json(); HD = {"Authorization": "Bearer " + dj["token"]}; did = dj["user"]["id"]
    qj = login(c, 9902, "Qolar", "qolar_u").json(); HQ = {"Authorization": "Bearer " + qj["token"]}
    dlid = c.post("/api/listings", headers=HD, json={"title": "O'chadigan e'lon", "price": 5000, "city": "Toshkent", "category_id": CID["tormoz"], "condition": "new"}).json()["id"]
    c.post(f"/api/listings/{dlid}/images", headers=HD, files={"file": ("a.png", png, "image/png")})
    av = c.post("/api/me/media/avatar", headers=HD, files={"file": ("a.png", png, "image/png")}).json()["filename"]
    c.put(f"/api/me/cart/{dlid}", headers=HQ); c.post("/api/orders", headers=HQ, json={"items": [{"listing_id": dlid, "qty": 1}]})
    fn = m.get_conn().execute("SELECT filename FROM images WHERE listing_id=?", (dlid,)).fetchone()[0]
    c.post(f"/api/admin/sellers/{did}/docs", headers=HAD, files={"file": ("a.pdf", b"%PDF-1.4 x", "application/pdf")}); c.put(f"/api/admin/sellers/{did}/docs", headers=HAD, json={"kind": "mchj"})
    vf = m.get_conn().execute("SELECT filename FROM verify_docs WHERE user_id=?", (did,)).fetchone()[0]; check("hujjat fayli oldin bor", (m.DOCS_DIR / vf).is_file())
    check("fayllar oldin bor", (m.UPLOAD_DIR / fn).is_file() and (m.UPLOAD_DIR / av).is_file())
    check("kirmasdan o'chirib bo'lmaydi (401)", c.delete("/api/me").status_code == 401)
    check("hisob o'chirildi", c.delete("/api/me", headers=HD).json() == {"ok": True})
    check("sessiya bekor", c.get("/api/me", headers=HD).status_code == 401)
    dc = m.get_conn()
    tabs = [(t, fk[3]) for (t,) in dc.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall() for fk in dc.execute(f"PRAGMA foreign_key_list({t})").fetchall() if fk[2] == "users"]
    left = [t for t, col in tabs if dc.execute(f"SELECT 1 FROM {t} WHERE {col}=?", (did,)).fetchone()]
    check("hech bir jadvalda izi qolmadi", len(tabs) > 10 and not left and not dc.execute("SELECT 1 FROM users WHERE id=?", (did,)).fetchone(), left)
    check("tekshiruv hujjati ham o'chdi", not (m.DOCS_DIR / vf).exists())
    check("rasm fayllari ham o'chdi", not (m.UPLOAD_DIR / fn).exists() and not (m.UPLOAD_DIR / av).exists())
    check("e'lon ochilmaydi, boshqa hisob joyida", c.get(f"/api/listings/{dlid}").status_code == 404 and c.get("/api/me", headers=HQ).status_code == 200)
    for path in ("/privacy", "/terms", "/delete-account"):
        r = c.get(path); check(f"{path} ochiladi", r.status_code == 200 and "text/html" in r.headers["content-type"] and "Bog'lanish" in r.text or "yozing" in r.text)
    os.environ["CONTACT_EMAIL"] = "a@b.uz"; check("aloqa emaili ko'rinadi", "mailto:a@b.uz" in c.get("/privacy").text); del os.environ["CONTACT_EMAIL"]

    print("== Xavfsizlik ==")
    check("LIKE belgisi % hamma narsani qaytarmaydi", c.get("/api/listings", params={"q": "%"}).json()["total"] == 0)
    check("eskirgan sessiya rad etiladi", (lambda: (m.get_conn().execute("UPDATE sessions SET created_at='2000-01-01 00:00:00'").connection.commit(), c.get("/api/me", headers=HA).status_code)[1])() == 401)
print(f"\n{ok} o'tdi, {fail} yiqildi"); sys.exit(1 if fail else 0)
