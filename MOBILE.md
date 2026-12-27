# ASVA: Android va iOS ilova

Ilova saytning o'zini ochadigan qobiq (Capacitor). Sayt yangilansa, ilovani qaytadan yuklash shart emas: foydalanuvchi har safar eng yangi saytni ko'radi.
Telegram orqali kirish ham shu usulda ishlaydi: «Telegram bilan kirish» Telegram ilovasini ochadi, START bosilgach ilovaga qaytiladi.

Fayllar: `mobile/` (Capacitor loyihasi), `.github/workflows/android-apk.yml` (APK ni GitHub o'zi yig'adi), `web/manifest.webmanifest` va `web/icons/` (PWA).

## 1. Hoziroq: saytni ilova sifatida o'rnatish (PWA, bepul)
- **Android (Chrome):** sayt → ⋮ menyu → «Ilovani o'rnatish» / «Bosh ekranga qo'shish».
- **iPhone (Safari):** Ulashish tugmasi → «Bosh ekranga qo'shish».

Ikonka ASVA nomi bilan bosh ekranda turadi va to'liq ekranda ochiladi.

## 2. Android APK (GitHub'da avtomatik yig'iladi)
1. Zipdagi hamma fayllarni GitHub repo ildiziga yuklang. Diqqat: `.github` papkasi nuqta bilan boshlangani uchun ba'zan ko'rinmaydi. Yuklagandan keyin repoda `.github/workflows/android-apk.yml` borligini tekshiring. Yo'q bo'lsa: Add file → Create new file → nomiga `.github/workflows/android-apk.yml` deb yozing va faylning ichini joylang.
2. GitHub → **Actions** → «Android APK» → **Run workflow**.
   - `site_url`: saytning HTTPS manzili (hozir `https://asvauz-production.up.railway.app`, domen ulangach `https://asva.uz`).
   - `app_id`: ilova identifikatori (`uz.asva.app`). Play Store'ga chiqargandan keyin uni o'zgartirib bo'lmaydi, shuning uchun hozirdan o'ylab qo'ying.
3. 5-10 daqiqadan keyin ish tugagach, sahifa pastidagi **Artifacts** → `asva-debug-apk` ni yuklab oling (zip ichida `app-debug.apk`).
4. APK ni telefonga o'tkazing va oching. Android «noma'lum manbadan o'rnatish»ga ruxsat so'raydi.

Bu **sinov (debug) APK**: do'stlarga yuborish va o'zingiz sinash uchun yaxshi, Google Play uchun emas.

## 3. Google Play'ga chiqarish
Play imzolangan **AAB** faylni talab qiladi. Uni GitHub yig'adi: Actions → «Google Play AAB».

### 3.1. Akkaunt (birinchi navbatda, eng ko'p vaqt oladi)
1. play.google.com/console → akkaunt turi: shaxsiy yoki tashkilot. Bir martalik to'lov 25 dollar.
2. Shaxsni tasdiqlash: pasportdagi ism va manzil aynan bir xil yozilsin. Haqiqiy Android telefonda Play Console ilovasi bilan qurilmani tasdiqlash ham so'raladi.
3. Yangi shaxsiy akkauntda kamida 12 sinovchi 14 kun uzluksiz yopiq sinovda turishi kerak. Zaxira uchun 15-20 kishi yig'ing.

### 3.2. Imzo kaliti (bir marta)
Java o'rnatilgan kompyuterda:
```
keytool -genkeypair -storetype PKCS12 -keystore upload.p12 -alias upload -keyalg RSA -keysize 2048 -validity 10000
```
GitHub → Settings → Secrets and variables → Actions → New repository secret:
| Nomi | Qiymati |
|---|---|
| `KEYSTORE_BASE64` | `upload.p12` ning base64 matni (PowerShell: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("upload.p12")) \| Set-Clipboard`) |
| `KEYSTORE_PASSWORD` | kalit paroli |
| `KEY_ALIAS` | `upload` |

`upload.p12` va parolni repoga qo'ymang, ikki joyda saqlang. Play App Signing yoqilgan bo'lsa, bu yuklash kaliti: yo'qolsa, Play Console orqali almashtirishni so'rash mumkin.

### 3.3. Play Console'da to'ldiriladigan havolalar
| Maydon | Manzil |
|---|---|
| Privacy policy | `https://DOMEN/privacy` |
| Account deletion URL | `https://DOMEN/delete-account` |
| Terms | `https://DOMEN/terms` |

Railway → Variables'ga `OWNER_NAME` va `CONTACT_EMAIL` ni qo'shing: ular shu sahifalarda ko'rinadi va Play'dagi nom va email bilan bir xil bo'lishi kerak.

## 4. iPhone (App Store)
- Kerak bo'ladi: **Mac kompyuter** (yoki ijaraga bulutdagi Mac / Codemagic kabi xizmat) va pullik **Apple Developer Program** akkaunti (yillik to'lov).
- Mac'da: `cd mobile && npm install && ASVA_URL=https://asva.uz node scripts/prepare.js && npx cap add ios && npx capacitor-assets generate --ios && npx cap sync ios && npx cap open ios`, so'ng Xcode'da imzo (Signing) sozlanadi va TestFlight orqali sinov, keyin App Store'ga yuboriladi.
- **Rad etilish xavfi.** Apple faqat saytni ko'rsatadigan ilovalarni ko'pincha rad etadi (minimal funksionallik talabi). Bundan tashqari, Telegram orqali kirish uchinchi tomon orqali kirish hisoblanadi, shuning uchun Apple kirish usuliga qo'shimcha talablar qo'yishi mumkin. Qabul qilinish ehtimolini oshirish uchun ilovaga haqiqiy mahalliy imkoniyatlar qo'shish kerak: push-bildirishnomalar, e'lonni ulashish, kamera bilan rasm olish va hokazo. Bu alohida ish.

## 5. Eslatmalar
- Domen ulangach (`asva.uz`), APK ni `site_url=https://asva.uz` bilan qaytadan yig'ing.
- Ilova ishlashi uchun telefonda Telegram o'rnatilgan bo'lishi kerak (kirish va sotuvchiga yozish uchun).
- Internet bo'lmasa, ilova «Internet yo'q» sahifasini ko'rsatadi (`mobile/www/offline.html`).
- Ikonka va ishga tushish ekrani `mobile/assets/` dan avtomatik yaratiladi. Ularni o'zgartirmoqchi bo'lsangiz, shu fayllarni almashtiring (`icon-only.png` 1024×1024, `splash.png` 2732×2732).
