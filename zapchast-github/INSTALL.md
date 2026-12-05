# Zapchast.uz: serverga o'rnatish (Ubuntu 22.04/24.04)

Kerak bo'ladi: VPS (1 CPU, 1 GB RAM yetadi), **domen** (A yozuvi serverning IP'siga qaratilgan) va Telegram akkaunti.
Telegram Mini App faqat **HTTPS** bilan ishlaydi, shuning uchun domen shart.

## 1. Botni yarating (Telegramda, 3 daqiqa)
1. @BotFather → `/newbot` → nom va username (`..._bot` bilan tugashi shart) → **token**ni saqlang.
2. O'zingizning Telegram ID'ngizni @userinfobot dan bilib oling: u admin ID'ngiz bo'ladi.
3. Telegramda **username** o'rnatilgan bo'lishi kerak (Sozlamalar → Username), aks holda e'lon bera olmaysiz.

## 1.1. Domen va bot username tanlash
- **Domen:** `.uz` domenni akkreditatsiyadan o'tgan registratorlar orqali ro'yxatdan o'tkaziladi; bo'shligini rasmiy reyestr `cctld.uz` saytidagi *whois* qidiruvida tekshiring. `.uz` uchun O'zbekistonda yashash yoki tovar belgisi egasi bo'lish talab qilinadi.
- **Bot username:** 5–32 belgi, faqat lotin harflari, raqam va `_`, **`bot` bilan tugashi shart**. Eng ishonchli tekshiruv: @BotFather → `/newbot` (band bo'lsa darhol «username is already taken» deydi). Brauzerda `t.me/<username>` ni ochib ham ko'rish mumkin: akkaunt nomi chiqsa, band.
- Tanlagach `.env` da `SITE_NAME`, `BOT_USERNAME` va ikkala URL'ni (`PUBLIC_URL`, `WEBAPP_URL`) yangilab, servislarni qayta ishga tushiring. Kodni o'zgartirish shart emas.

## 2. Serverni tayyorlang
```bash
sudo apt update && sudo apt install -y python3-venv sqlite3 unzip caddy
sudo adduser --system --group --home /opt/zapchast zapchast
```

## 3. Fayllarni joylang
Arxivni serverga yuklang (`scp zapchast.zip user@SERVER:/tmp/`), keyin:
```bash
sudo unzip /tmp/zapchast.zip -d /opt/ && sudo chown -R zapchast:zapchast /opt/zapchast
cd /opt/zapchast
sudo -u zapchast python3 -m venv .venv
sudo -u zapchast .venv/bin/pip install -r requirements.txt
sudo -u zapchast mkdir -p data/uploads
```

## 4. Sozlamalar
```bash
sudo -u zapchast cp .env.example .env
sudo -u zapchast nano .env          # BOT_TOKEN, BOT_USERNAME, domen, ADMIN_TELEGRAM_IDS ...
openssl rand -hex 24                # chiqqan qiymatni BOT_API_SECRET ga yozing
sudo chmod 600 .env
```

## 5. Ishga tushirish
```bash
sudo cp deploy/zapchast-*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now zapchast-web zapchast-bot
# HTTPS (domenni Caddyfile ichida o'zgartiring):
sudo cp deploy/Caddyfile /etc/caddy/Caddyfile && sudo systemctl reload caddy
```
Tekshirish:
```bash
systemctl status zapchast-web zapchast-bot      # ikkalasi active (running)
curl https://sizning-domen.uz/api/config        # {"bot_username": "...", "login_enabled": true, ...}
journalctl -u zapchast-bot -f                   # bot jurnali
```
Keyin telefoningizda botingizga `/start` yozing: «Ilovani ochish» tugmasi chiqadi, `/balans` ishlaydi.
Saytda «Telegram bilan kirish» → botga o'tadi → START → saytda kirgan bo'lasiz.

## 6. Kundalik ish
- **Moderatsiya:** `https://domen/#/admin` (faqat `ADMIN_TELEGRAM_IDS` dagilar). Shikoyatlar kelganda botdan xabar keladi.
- **Balans to'ldirish:** foydalanuvchi to'lovni sizga yuboradi → admin panel → «Balansni to'ldirish».
- **Zaxira:** `crontab -e` (zapchast foydalanuvchisi bilan): `0 3 * * * /opt/zapchast/deploy/backup.sh`. Zaxirani serverdan tashqariga ham nusxalang.
- **Yangilash:** yangi fayllarni joylang (`data/` va `.env` ga tegmang), `sudo systemctl restart zapchast-web zapchast-bot`. Baza o'zi yangilanadi.

## Muammolar
| Belgi | Sabab |
|---|---|
| Saytga kirishda «Kirish ishlamayapti» | `BOT_USERNAME` yoki `BOT_API_SECRET` bo'sh yoki ikki servisda har xil |
| Bot «Ilovani ochish» tugmasini ko'rsatmaydi | `WEBAPP_URL` `https://` bilan boshlanmagan |
| Mini App'da «imzo xato» | `BOT_TOKEN` noto'g'ri yoki boshqa botniki |
| Rasm yuklanmaydi (413) | Caddyfile'dagi `max_size` olib tashlangan |
| E'lon bermoqchi bo'lganda «username» xatosi | Telegramda username o'rnating |

## Hali yo'q
Payme/Click orqali avtomatik to'lov, «sotib oldim» tasdig'i, SMS. Batafsil: `README.md`.
