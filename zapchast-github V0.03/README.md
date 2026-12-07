# ASVEQ.UZ: velosiped va avtozapchastlarni arzon sotuvchilardan toping

**G'oya.** Bozordagi qimmat sotuvchilar o'rniga arzonlarini tez va qulay topish.
Sotuvchi ham, xaridor ham **Telegram akkaunti bilan** kiradi. Xaridor e'lonlarni ko'rib, narxlarni solishtiradi va
sotuvchi bilan **Telegramda o'zi** narx, to'lov turi va yetkazib berishni kelishib oladi.
Sayt oddiy veb-sayt sifatida ham, **Telegram bot ichida ilova (Mini App)** sifatida ham ishlaydi.

## Imkoniyatlar
- **Narx solishtirish:** qidiruvda eng arzon / o'rtacha / eng qimmat narx, «Eng arzon» va «O'rtachadan −N%» belgilari,
  e'lon sahifasida shu toifa va holatdagi boshqa e'lonlarga nisbatan narx o'rni. Qidiruv avval arzonini chiqaradi.
- **Telegram orqali kirish:** parol va telefon yo'q. Saytda «Telegram bilan kirish» → botda START. Telegram ichida avtomatik.
- **Sotuvchiga yozish:** xaridor tugmani bosadi → Telegramda sotuvchi bilan chat ochiladi, sotuvchiga botdan xabar boradi
  (bir xaridor bir e'londan bir marta, spam yo'q). Sotuvchi username'i faqat kirganlarga ko'rinadi.
- **Bot:** Mini App'ni ochadi, matn yozsangiz eng arzon 5 ta e'lonni topadi, `t.me/<bot>?start=l123` e'lonni ochadi.
- E'lon berish (8 tagacha rasm), kategoriyalar, filtr, sevimlilar, kabinet («Sotildi», o'chirish, nechta xaridor yozgani).
- Yorug' va qorong'i rejim, klaviatura va ekran o'qigichlar uchun moslangan (Apple HIG bo'yicha tekshirilgan).

## Sozlash
1. **Bot yarating:** Telegramda @BotFather → `/newbot` → token va username oling.
2. **Ochiq HTTPS manzil kerak.** Telegram Mini App'ni faqat HTTPS orqali ochadi. Sinash uchun:
   `cloudflared tunnel --url http://localhost:8000` (yoki ngrok), productionda nginx/Caddy orqasida.
3. **Muhit o'zgaruvchilari:**
```bash
export SITE_NAME=sizning-domen.uz         # sayt nomi (logotip, sarlavha, bot matni)
export BOT_TOKEN=123456:ABC...            # BotFather tokeni
export BOT_USERNAME=zapchast_bot          # @ belgisiz
export BOT_API_SECRET=$(openssl rand -hex 24)   # bot va sayt orasidagi umumiy sir (ikkalasida bir xil)
export PUBLIC_URL=https://sizning-domen.uz      # sotuvchiga xabardagi havolalar uchun
export WEBAPP_URL=https://sizning-domen.uz      # Mini App manzili (bot uchun)
export API_URL=http://127.0.0.1:8000            # bot saytga ichkaridan murojaat qiladi
```
4. **Ishga tushirish:**
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app                # sayt va API (8000)
python -m bot.bot                   # bot (alohida terminalda, o'sha o'zgaruvchilar bilan)
```
Bot ishga tushganda pastki chapdagi «Menyu» tugmasini avtomatik Mini App'ga bog'laydi.
Ixtiyoriy: BotFather → `/newapp` bilan to'g'ridan-to'g'ri havola (`t.me/<bot>/<app>?startapp=l123`) ham ishlaydi.

## Moderatsiya
- **Shikoyat:** e'lon sahifasida «Shikoyat qilish» (aldov, soxta past narx, sotilgan, noto'g'ri toifa, taqiqlangan, boshqa).
  Bir foydalanuvchi bir e'longa bir marta, kuniga ko'pi bilan 20 ta shikoyat qila oladi.
- **Avto-yashirish:** `REPORT_AUTOHIDE` (standart 3) ta xaridor shikoyat qilsa e'lon vaqtincha yashiriladi, qidiruvda va narx
  statistikasida qatnashmaydi, sotuvchiga botdan xabar boradi. `0` qilsangiz o'chadi (faqat qo'lda moderatsiya).
- **Moderatorlar:** `ADMIN_TELEGRAM_IDS=123456,789012` (Telegram ID'ni @userinfobot dan bilib oling). Ular saytda `#/admin`
  sahifasini ko'radi, har yangi shikoyat haqida botdan xabar oladi. Amallar: «Muammo yo'q» (yashirilgan bo'lsa qaytaradi),
  «E'lonni yashirish», «Sotuvchini bloklash» (barcha e'lonlari yashiriladi, kira olmaydi).
- Avto-yashirishdan suiiste'mol qilish mumkin (bir necha soxta akkaunt bilan raqobatchini yashirish), shuning uchun moderator
  navbatini muntazam ko'rib turing, kerak bo'lsa `REPORT_AUTOHIDE` ni oshiring.

- **Blokdan chiqarish:** admin panelidagi «Bloklanganlar» bo'limidan. Foydalanuvchi qayta kira oladi, e'lonlari esa yashirin qoladi va «Yashirilgan e'lonlar» orqali bittalab qaytariladi.

## TOP va balans

- Har bir foydalanuvchida **balans** bor. Sotuvchi kabinetda e'lonni **3–7 kunga TOPga chiqaradi**: narx `TOP_PRICE_PER_DAY` (standart 5000 so'm/kun) × kun, balansdan yechiladi (yechish atomik, balans manfiyga tushmaydi, har bir amal «Hisob tarixi»da).
- TOP e'lon «yangi» tartibida eng tepada turadi, kartada «TOP» belgisi bor. «Arzonidan» tartibida (saytning asosiy rejimi) narx tartibi buzilmaydi: TOP e'lonlar ro'yxat tepasida alohida «TOP e'lonlar» qatorida (4 tagacha, tasodifiy aylanadi) chiqadi. **TOP narx statistikasiga, «arzon/qimmat» belgilariga ta'sir qilmaydi.**
- TOP faqat faol e'londa ko'rinadi: sotilgan, muddati tugagan yoki yashirilgan e'londa to'xtaydi (pul qaytarilmaydi). Allaqachon TOPdagi e'lonni qayta TOPga chiqarib bo'lmaydi.
- **Botda:** `/balans` buyrug'i yoki pastdagi «💳 Mening balansim» tugmasi balansni, oxirgi 5 ta amalni va hozir TOPda turgan e'lonlarni ko'rsatadi (bot backend'dan `X-Bot-Secret` bilan so'raydi; ro'yxatdan o'tmagan foydalanuvchi yaratilmaydi). Buyruqlar menyusi bot ishga tushganda o'zi o'rnatiladi. Tugma 1-marta `/start` bosilganda chiqadi.
- **Balansni to'ldirish hozircha qo'lda:** to'lov provayderi (Payme/Click) ulanmagan. Foydalanuvchi to'lovni sizga yuboradi (`TOPUP_NOTE` matni kabinetda ko'rinadi, masalan karta raqami va Telegram), siz admin panelidagi «Balansni to'ldirish» orqali summani qo'shasiz, foydalanuvchiga botdan xabar boradi. Payme/Click uchun keyingi qadam: merchant hisobi va webhook, `topup` funksiyasi tayyor.

## Sotuvchi reytingi

- Sotuvchiga **Telegramda yozgan** (e'londa «Sotuvchiga yozish»ni bosgan) xaridor 1–5 baho va sharh qoldiradi; har xaridor har sotuvchiga bitta baho (qayta yuborsa tahrirlanadi). O'z-o'ziga baho qo'yib bo'lmaydi.
- O'rtacha baho e'lon sahifasida, alohida sotuvchi sahifasida (`#/seller/<id>`) sharhlar va faol e'lonlari bilan ko'rinadi. Xaridorning username'i oshkor qilinmaydi, faqat ismi.
- **Cheklov:** «yozgan» sharti arzon (bitta bosish), shuning uchun yolg'on akkauntlar bilan baho yig'ish mumkin. Haqiqiy foydalanuvchilar kelgach «sotib oldim» tasdig'i (sotuvchi tasdiqlaydi) va sharh bo'yicha shikoyat qo'shish kerak.

## Lenta, kuzatish va sevimli kategoriyalar
- Bosh sahifa: Instagram kabi lenta, pastdan tepaga suriladi. Tablar: **Sizga** (shaxsiy tanlov), **Obunalar**, **Sevimli** (sevimli kategoriyalar), **Ko'rilgan**.
- «Sizga» ball bilan tuziladi: kuzatilgan sotuvchi, sevimli kategoriya, ko'rilgan/qidirilgan mavzular, TOP va yangilik. Kirmaganlar uchun brauzerdagi ko'rilgan va qidirganlari ishlatiladi.
- Sarlavhadagi 4 yo'nalish (Avtomobil, Skuter, Velosiped, Ehtiyot qismlar) bosilganda bo'limlar ochiladi, har birining yonidagi ☆ sevimli kategoriya qiladi.
- Sotuvchini «+ Kuzatish» bilan kuzatish mumkin: u yangi e'lon qo'ysa, bot Telegramda xabar yuboradi.
- Yo'nalish va bo'limlar `app/db.py` dagi `CATEGORIES` ro'yxatida; o'zgartirsangiz, qayta ishga tushganda baza o'zi yangilanadi.

## Baholash
- Sotuvchini 1–5 yulduz (bosiladigan) va sharh bilan baholash mumkin; faqat u bilan Telegramda bog'langan xaridor baholay oladi.
- O'rtacha baho (★ 4.8) e'lon kartalarida, lentada, e'lon va sotuvchi sahifasida ko'rinadi.
- Bot xaridorga sotuvchi bilan bog'langandan 2 kun o'tgach «Sotuvchini baholang» deb yozadi (★ tugmalari bilan, bir marta). Tugma bosilsa baho shu zahoti saqlanadi.

## E'lon muddati

Eskirgan narxlar solishtirishni buzmasligi uchun e'lon cheklangan muddat faol turadi.

- E'lon `LISTING_TTL_DAYS` (standart 30) kun faol turadi; muddat e'lon berilganda, yangilanganda yoki «sotildi»dan qayta faollashtirilganda qayta boshlanadi.
- Tugashiga `LISTING_REMIND_DAYS` (standart 3) kun qolganda sotuvchiga bot orqali eslatma boradi (bir marta), muddat tugaganda ham xabar keladi.
- Muddati tugagan e'lon qidiruvda, narx statistikasida va sevimlilarda ko'rinmaydi; faqat egasi (va admin) ko'radi.
- Sotuvchi kabinetda «Yangilash»ni bosadi: narxni tasdiqlaydi yoki o'zgartiradi (`POST /api/listings/{id}/renew`). Yangilash muddat tugashiga 7 kundan kam qolganda yoki tugagandan keyin mumkin.
- Tozalash server ishga tushganda, har soatda va qidiruv paytida (daqiqada ko'pi bilan bir marta) bajariladi. Eski bazalar o'zi migratsiya qilinadi.

## Muhim eslatmalar
- Sotuvchi **Telegram username** o'rnatgan bo'lishi kerak (Sozlamalar → Username), aks holda e'lon bera olmaydi.
- Sotuvchiga xabar yuborilishi uchun u botda kamida bir marta START bosgan bo'lishi kerak (kirish shuni o'zi bajaradi).
- `BOT_TOKEN` yo'q bo'lsa Mini App kirishi, `BOT_USERNAME` + `BOT_API_SECRET` yo'q bo'lsa saytdan Telegram orqali kirish o'chadi.
- Eski telefon/parolli versiyadagi `zapchast.db` ni o'chiring: baza tuzilishi o'zgargan.
- Pul to'lovlari platformada yo'q: xaridor va sotuvchi o'zlari kelishadi. Saytda «oldindan to'lov qilmang» ogohlantirishi bor.

## Tuzilma
`app/` backend (FastAPI + SQLite) · `web/` sayt va Mini App · `bot/` Telegram bot · `tests/` testlar · `uploads/` rasmlar

## Testlar
```bash
python tests/test_api.py     # imzo tekshiruvi, bot orqali kirish, ruxsatlar, spam himoyasi, narx statistikasi
```

## Hali yo'q (haqiqiy foydalanuvchilar oldidan)
Payme/Click orqali avtomatik balans to'ldirish, «sotib oldim» tasdig'i, sharhga shikoyat, TOP uchun pul qaytarish qoidalari.
