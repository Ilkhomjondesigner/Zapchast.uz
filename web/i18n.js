/* Rus tili: sayt matnlari o'zbekcha yoziladi, rus tilida ekranga chiqishdan oldin shu lug'at bo'yicha almashtiriladi.
   Yangi matn qo'shsangiz va u rus tilida chiqmasa, uni shu yerga (D) qo'shing. Foydalanuvchi matnlari (e'lon nomi, tavsif) tarjima qilinmaydi. */
(function () {
  if (typeof LANG === 'undefined' || LANG !== 'ru') return;
  const D = {
    // --- umumiy
    "Buyurtma yuborildi": "Заказ отправлен", "Sotuvchiga ham, sizga ham botdan rasmli xabar bordi. Endi sotuvchiga Telegramda yozing:": "Продавцу и вам пришло сообщение от бота с фото. Теперь напишите продавцу в Telegram:",
    "Barchasini buyurtma berish": "Заказать всё", "Hammasini buyurtma berish": "Заказать всё", "Narxi kelishiladiganlar kirmagan": "Договорные цены не включены", "Buyurtma uchun mahsulot yo'q": "Нет товаров для заказа",
    "Buyurtma yuborildi. Telegramda sotuvchiga yozing": "Заказ отправлен. Напишите продавцу в Telegram",
    "Narxi kelishiladigan e'lonlar summaga kirmagan.": "Объявления с договорной ценой не включены в сумму.", "Yuborilmadi:": "Не отправлено:",
    "Oxirgi to'ldirishlar": "Последние пополнения", "Qaytarish": "Вернуть", "Summa noto'g'ri": "Неверная сумма",
    "Katta summa: nollar sonini yana bir bor tekshiring.": "Большая сумма: ещё раз проверьте количество нулей.",
    "Balans tuzatildi": "Баланс исправлен",
    "Tasdiqlangan sotuvchi": "Проверенный продавец", "TASDIQLANGAN SOTUVCHI": "ПРОВЕРЕННЫЙ ПРОДАВЕЦ",
    "Moderator bu sotuvchining shaxsini tekshirdi va hujjatlarini ko'rdi. Tovar sizni shubhalantirsa, bizga yozing, sotuvchini qaytadan tekshiramiz.": "Модератор проверил личность этого продавца и ознакомился с его документами. Если товар вызывает сомнения, напишите нам — мы перепроверим продавца.",
    "Bizga yozish": "Написать нам", "Xo'p": "Хорошо",
    "Balans va tasdiqlangan belgi": "Баланс и значок проверки", "Tasdiqlangan qilish": "Сделать проверенным", "Galochkani olib tashlash": "Убрать галочку",
    "Galochka berildi": "Галочка выдана", "Galochka olib tashlandi": "Галочка убрана",
    "Akkauntingiz tasdiqlandi": "Ваш аккаунт подтверждён", "Profilingiz va e'lonlaringizda tasdiqlangan sotuvchi belgisi ko'rinadi": "В профиле и объявлениях будет виден значок проверенного продавца",
    "ASVA": "ASVA", "Asosiy tarkibga o'tish": "Перейти к основному содержимому", "E'lon berish": "Подать объявление", "Sozlamalar": "Настройки",
    "Asosiy bo'limlar": "Основные разделы", "Yo'nalishlar": "Направления", "Asosiy": "Основное",
    "Bosh": "Главная", "Sevimli": "Избранное", "Qidiruv": "Поиск", "Savat": "Корзина", "Profil": "Профиль",
    "Avto": "Авто", "Skuter": "Скутер", "Velo": "Вело", "Asbob": "Инстр.", "Avtomobil": "Автомобиль", "Velosiped": "Велосипед", "Asbob-uskunalar": "Инструменты и оборудование",
    "Kirish": "Войти", "Orqaga": "Назад", "Yuklanmoqda": "Загрузка", "Yuborilmoqda": "Отправка", "Yuborish": "Отправить", "Qidirish": "Искать", "Qo'llash": "Применить",
    "Xatolik yuz berdi": "Произошла ошибка", "Sahifa topilmadi": "Страница не найдена", "Ma'lumotlarni to'g'ri to'ldiring": "Заполните данные правильно",
    "Tanlang": "Выберите", "Barchasi": "Все", "Hammasi": "Все", "Olib tashlash": "Убрать", "O'chirish": "Удалить", "Bekor qilish": "Отменить", "Izoh": "Комментарий",
    "so'm": "сум", "Kelishiladi": "Договорная", "Eski narx": "Старая цена", "hozir": "сейчас", "Yangi": "Новое", "Ishlatilgan": "Б/у", "Yangilari": "Сначала новые",
    "Avval arzon": "Сначала дешёвые", "Avval qimmat": "Сначала дорогие", "Eng arzon": "Самая низкая цена", "Eng qimmat": "Самая высокая", "O'rtacha": "Средняя",
    // --- bosh sahifa
    "Skidka / Aksiya": "Скидки / Акции", "Aksiyadagi e'lonlar": "Объявления по акции", "E'lonlar": "Объявления", "Sizga mos lenta": "Лента для вас",
    "Sotib olish": "Купить", "Yana ko'rsatish": "Показать ещё", "Hali e'lon yo'q.": "Пока нет объявлений.", "Birinchi e'lonni siz bering": "Разместите первое объявление",
    "Hech narsa topilmadi.": "Ничего не найдено.", "Filtrni o'zgartiring yoki": "Измените фильтр или", "birinchi e'lonni siz bering": "разместите первое объявление",
    "Kategoriyalar": "Категории", "Filtr": "Фильтр", "Holati": "Состояние", "Shahar": "Город", "Barcha shaharlar": "Все города", "Saralash": "Сортировка",
    "Narx (so'm)": "Цена (сум)", "Narx, dan": "Цена, от", "Narx, gacha": "Цена, до", "dan": "от", "gacha": "до", "Narxlar": "Цены", "TOP e'lonlar": "ТОП-объявления",
    "Sahifalar": "Страницы", "Oxirgi qidiruvlar": "Недавние запросы",
    // --- lenta
    "Sizga": "Для вас", "Obunalar": "Подписки", "Ko'rilgan": "Просмотренные", "Lenta": "Лента", "E'lonlar lentasi": "Лента объявлений", "E'lonlar. Pastdan tepaga suring": "Объявления. Листайте вверх",
    "Rasmlar": "Фото", "Batafsil": "Подробнее", "+ Kuzatish": "+ Подписаться", "Kuzatilmoqda": "Вы подписаны", "Hozircha hammasi shu.": "Пока это всё.",
    "Bu bo'limni ko'rish uchun Telegram orqali kiring.": "Чтобы увидеть этот раздел, войдите через Telegram.",
    "Hali hech kimni kuzatmayapsiz. E'londa sotuvchi yonidagi «+ Kuzatish» tugmasini bosing, uning yangi e'lonlari shu yerda chiqadi.": "Вы пока ни на кого не подписаны. Нажмите «+ Подписаться» рядом с продавцом в объявлении, и его новые объявления появятся здесь.",
    "Sevimli kategoriya yo'q. Yuqoridagi yo'nalishni oching va bo'lim yonidagi ☆ ni bosing.": "Нет избранных категорий. Откройте направление вверху и нажмите ☆ рядом с разделом.",
    "Hali e'lon ko'rmagansiz.": "Вы пока не просматривали объявления.", "Hozircha e'lon yo'q. Birinchi e'lonni siz bering.": "Пока нет объявлений. Разместите первое.",
    "Kuzatayotgan sotuvchingiz": "Продавец, на которого вы подписаны", "Sevimli kategoriya": "Избранная категория", "Oxirgi ko'rganingizga o'xshash": "Похоже на недавно просмотренное",
    "Sevimlilaringizga o'xshash": "Похоже на ваше избранное", "Yangi e'lon": "Новое объявление",
    "Sevimli kategoriyalar lentasi": "Лента избранных категорий", "Kuzatayotgan sotuvchilarim": "Продавцы, на которых я подписан", "Oxirgi ko'rilganlar": "Недавно просмотренные",
    // --- sevimli, savat, qidiruv
    "Sevimlilar": "Избранное", "Sevimli e'lonlar yo'q. Yoqqan e'londagi ♡ tugmasini bosing.": "Нет избранных объявлений. Нажмите ♡ на понравившемся.",
    "Tanlab qo'ygan e'lonlaringiz. To'lov saytda emas: «Buyurtma berish» sotuvchi bilan Telegramda bog'laydi, narx va yetkazib berishni u bilan kelishasiz.": "Объявления, которые вы отложили. Оплаты на сайте нет: «Заказать» связывает с продавцом в Telegram, цену и доставку вы согласуете с ним.",
    "Savat bo'sh.": "Корзина пуста.", "E'londagi savat tugmasini bosib, keyin yozmoqchi bo'lganlaringizni shu yerga yig'ing.": "Нажимайте значок корзины в объявлении и собирайте здесь те, кому хотите написать.",
    "E'lonlarga o'tish": "Перейти к объявлениям", "Mavjud emas": "Недоступно", "Savatdan olib tashlash": "Убрать из корзины", "Savatga qo'shish": "Добавить в корзину",
    "Sevimlilardan olib tashlash": "Убрать из избранного", "Sevimlilarga qo'shish": "Добавить в избранное",
    "Sevimlilarga qo'shildi": "Добавлено в избранное", "Sevimlilardan olib tashlandi": "Убрано из избранного", "Savatga qo'shildi": "Добавлено в корзину", "Savatdan olib tashlandi": "Убрано из корзины",
    "Sevimli kategoriyaga qo'shildi": "Добавлено в избранные категории", "Sevimli kategoriyadan olib tashlandi": "Убрано из избранных категорий",
    "Yo'nalishlar ": "Направления ",
    // --- profil, sozlamalar
    "Mening e'lonlarim": "Мои объявления", "Mening bo'limlarim": "Мои разделы", "Sotuvchi sahifam va baholarim": "Моя страница продавца и оценки", "Telegram username yo'q": "Нет Telegram username",
    "Til": "Язык", "Akkaunt": "Аккаунт", "Chiqish": "Выйти", "Moderatsiya": "Модерация", "Mening e'lonlarim va balans": "Мои объявления и баланс",
    "Sotuvchi ham, xaridor ham Telegram akkaunti bilan kiradi.": "И продавец, и покупатель входят через аккаунт Telegram.",
    "Avtomobil, skuter, velosiped va asbob-uskunalar. Egasidan egasiga, kelishuv Telegramda.": "Автомобили, скутеры, велосипеды и инструменты. От владельца к владельцу, договорённость в Telegram.",
    "Telegram orqali kirish": "Войти через Telegram", "Balans": "Баланс", "Hisob tarixi": "История счёта", "To'ldirish": "Пополнение",
    // --- e'lon sahifasi
    "Tavsif": "Описание", "Tavsif kiritilmagan": "Описание не указано", "Kategoriya": "Категория", "Brend": "Бренд", "Shikoyat qilish": "Пожаловаться", "Sabab": "Причина",
    "Sotuvchiga Telegramda yozish": "Написать продавцу в Telegram", "Kirib, sotuvchiga yozish": "Войти и написать продавцу", "Telegramni ochish": "Открыть Telegram",
    "Narx solishtirish": "Сравнение цен", "Arzon": "Дёшево", "Qimmat": "Дорого", "Sotilgan": "Продано", "E'lon sotilgan": "Объявление продано",
    "Bu sizning e'loningiz. Boshqarish": "Это ваше объявление. Управление", "Moderatsiya sahifasi": "Страница модерации", "Sotuvchini baholang": "Оцените продавца",
    "Bahoyingizni o'zgartirish": "Изменить оценку", "Baho (1 dan 5 gacha yulduz)": "Оценка (от 1 до 5 звёзд)", "Sharh (ixtiyoriy)": "Отзыв (по желанию)",
    "Sharhlar": "Отзывы", "Hali baholanmagan": "Пока нет оценок", "Sotuvchini baholash uchun avval unga Telegramda yozing.": "Чтобы оценить продавца, сначала напишите ему в Telegram.",
    "Rahmat! Bahoyingiz saqlandi": "Спасибо! Ваша оценка сохранена", "Shikoyat yuborildi": "Жалоба отправлена", "Shikoyat yuborish": "Отправить жалобу", "Shikoyat yuborildi": "Жалоба отправлена",
    "Nima noto'g'ri?": "Что не так?", "Aldov yoki firibgarlik": "Обман или мошенничество", "Narx haqiqiy emas (qiziqtirish uchun past narx)": "Цена ненастоящая (заниженная для привлечения)",
    "Allaqachon sotilgan": "Уже продано", "Noto'g'ri toifa yoki ma'lumot": "Неверная категория или данные", "Taqiqlangan mahsulot": "Запрещённый товар", "Boshqa sabab": "Другая причина",
    // --- e'lon berish
    "Yangi e'lon": "Новое объявление", "Sarlavha": "Заголовок", "Brend yoki model": "Бренд или модель", "Masalan: Nexia 2 tormoz kolodkasi": "Например: тормозные колодки Nexia 2",
    "Narx": "Цена", "Necha kun": "Сколько дней", "Rasmlar ": "Фото ", "E'lonni joylash": "Разместить объявление", "E'lon joylandi": "Объявление размещено",
    "Chegirma qo'yish (ixtiyoriy)": "Скидка (по желанию)", "Eski narx (so'm)": "Старая цена (сум)", "Chegirmasiz": "Без скидки", "Chegirma qo'yish": "Установить скидку",
    "Eski narx hozirgi narxdan yuqori bo'lsa, e'lon bosh sahifadagi «Skidka / Aksiya» bo'limida chiqadi.": "Если старая цена выше текущей, объявление появится в разделе «Скидки / Акции» на главной.",
    "Qaysi mashinaga mos, holati, kafolat, yetkazib berish imkoniyati": "Для какой машины подходит, состояние, гарантия, возможность доставки",
    "8 tagacha, JPG, PNG yoki WEBP, har biri 5 MB gacha": "До 8 файлов, JPG, PNG или WEBP, каждый до 5 МБ",
    "Chegirma narxi (so'm)": "Цена со скидкой (сум)", "Chegirma narxi oddiy narxdan past bo'lishi kerak": "Цена со скидкой должна быть ниже обычной",
    "Yuqoridagi narx oddiy narx bo'ladi. Bu yerga chegirmadagi (arzonroq) narxni yozing: e'lon bosh sahifadagi «Skidka / Aksiya» bo'limida chiqadi, muddat tugagach oddiy narx qaytadi.": "Цена выше станет обычной. Укажите здесь цену со скидкой (ниже): объявление появится в разделе «Скидки / Акции» на главной, после окончания срока вернётся обычная цена.",
    "Maxfiylik siyosati": "Политика конфиденциальности", "Foydalanish shartlari": "Условия использования", "Hisobni o'chirish": "Удаление аккаунта",
    "Profil, e'lonlar, rasmlar, buyurtmalar, baholar va balans butunlay o'chadi. Qaytarib bo'lmaydi.": "Профиль, объявления, фото, заказы, отзывы и баланс будут удалены навсегда. Отменить нельзя.",
    "Hisobimni butunlay o'chirish": "Удалить мой аккаунт навсегда", "Hisobingiz o'chirildi": "Ваш аккаунт удалён",
    "Hisobingiz va undagi hamma narsa (e'lonlar, balans, tarix) butunlay o'chadi. Davom etasizmi?": "Ваш аккаунт и всё в нём (объявления, баланс, история) будет удалено навсегда. Продолжить?",
    "Oxirgi tasdiq: hisobni qaytarib bo'lmaydi. O'chirilsinmi?": "Последнее подтверждение: аккаунт нельзя восстановить. Удалить?",
    "Ma'lumotlaringiz saytdan olib tashlandi. Telegram orqali qayta kirsangiz, yangi bo'sh hisob ochiladi.": "Ваши данные удалены с сайта. При повторном входе через Telegram откроется новый пустой аккаунт.",
    "Chegirma narxini kiriting": "Укажите цену со скидкой", "Chegirma narxi oddiy narxdan past bo'lishi kerak": "Цена со скидкой должна быть ниже обычной", "Chegirma narxi haddan tashqari past": "Цена со скидкой слишком низкая",
    "Oddiy narx:": "Обычная цена:", "Chegirmadagi narxni kiriting:": "Укажите цену со скидкой:",
    "Chegirma qo'yildi": "Скидка установлена", "Chegirma bekor qilindi": "Скидка отменена", "Chegirmani qo'yish": "Установить скидку", "Chegirmani yangilash": "Обновить скидку",
    // --- kabinet
    "Yangilash": "Продлить", "TOPga chiqarish": "Поднять в ТОП", "E'lon yangilandi": "Объявление продлено", "E'lon TOPga chiqdi": "Объявление поднято в ТОП", "E'lon o'chirildi": "Объявление удалено",
    "E'lon o'chirilsinmi? Buni qaytarib bo'lmaydi.": "Удалить объявление? Это нельзя отменить.", "Tasdiqlab yangilash (30 kun)": "Подтвердить и продлить (30 дней)",
    "Tekshiruvda": "На проверке", "Muddati tugagan": "Срок истёк", "Hali e'lon yo'q.": "Пока нет объявлений.", "E'lon bering": "Разместите объявление",
    // --- kuzatish
    "Kuzatyapsiz: yangi e'lonlari haqida Telegramda xabar olasiz": "Вы подписаны: о новых объявлениях сообщим в Telegram", "Kuzatish bekor qilindi": "Подписка отменена",
    "Sotuvchiga xabar yuborildi. Telegramda yozishingiz mumkin": "Продавцу отправлено сообщение. Можете написать ему в Telegram",
    // --- kirish
    "Telegram akkauntingiz bilan bir tugma bosib kirasiz. Parol kerak emas.": "Войдите аккаунтом Telegram одной кнопкой. Пароль не нужен.",
    "1. Telegram ochiladi. Botda": "1. Откроется Telegram. В боте нажмите", "2. Shu sahifaga qaytsangiz, avtomatik kirasiz.": "2. Вернитесь на эту страницу, и вход произойдёт автоматически.",
    "Telegram bot hali sozlanmagan (BOT_USERNAME va BOT_API_SECRET). README'ga qarang.": "Telegram-бот ещё не настроен (BOT_USERNAME и BOT_API_SECRET). См. README.",
    // --- shaharlar
    "Toshkent": "Ташкент", "Samarqand": "Самарканд", "Buxoro": "Бухара", "Andijon": "Андижан", "Farg'ona": "Фергана", "Namangan": "Наманган", "Qarshi": "Карши", "Nukus": "Нукус",
    "Urganch": "Ургенч", "Jizzax": "Джизак", "Termiz": "Термез", "Navoiy": "Навои", "Guliston": "Гулистан",
    // --- kategoriyalar
    "Dvigatel va uzatmalar qutisi": "Двигатель и КПП", "Tormoz tizimi": "Тормозная система", "Osma (podveska) va rul": "Подвеска и рулевое", "Kuzov va optika": "Кузов и оптика",
    "Elektr jihozlari va akkumulyator": "Электрика и аккумулятор", "Shina va disklar": "Шины и диски", "Moy va suyuqliklar": "Масла и жидкости", "Salon va aksessuarlar": "Салон и аксессуары",
    "Dvigatel va variator": "Двигатель и вариатор", "Elektr va akkumulyator": "Электрика и аккумулятор", "Kuzov va plastik": "Кузов и пластик", "Moy va filtrlar": "Масла и фильтры",
    "Velosipedlar": "Велосипеды", "Velosiped ehtiyot qismlari": "Запчасти для велосипедов", "Velo aksessuarlar va kiyim": "Велоаксессуары и одежда",
    "Qo'l asboblari": "Ручной инструмент", "Elektr asboblari": "Электроинструмент", "O'lchov va diagnostika": "Измерения и диагностика", "Ustaxona jihozlari": "Оборудование для мастерской", "Boshqa asboblar": "Прочие инструменты",
    // --- admin
    "Bu sahifa faqat moderatorlar uchun.": "Эта страница только для модераторов.", "Shikoyatlar": "Жалобы", "Yashirilgan e'lonlar": "Скрытые объявления", "Bloklanganlar": "Заблокированные",
    "Ko'rib chiqiladigan shikoyat yo'q.": "Жалоб для рассмотрения нет.", "Yashirilgan e'lon yo'q.": "Скрытых объявлений нет.", "Balansni to'ldirish": "Пополнение баланса",
    "Foydalanuvchi (@username, ism yoki Telegram ID)": "Пользователь (@username, имя или Telegram ID)", "Summa (so'm)": "Сумма (сум)", "Izoh (chek raqami)": "Комментарий (номер чека)",
    "Blok olib tashlandi": "Блокировка снята", "Bajarildi: muammo yo'q": "Готово: проблем нет", "E'lon yashirildi": "Объявление скрыто",
    // --- server xabarlari
    "Akkauntingiz bloklangan": "Ваш аккаунт заблокирован", "Avval sotuvchiga yozgan bo'lishingiz kerak": "Сначала нужно написать продавцу", "Baho faqat sotuvchiga yozgan xaridorlar uchun": "Оценить может только покупатель, писавший продавцу",
    "Baholash mumkin emas": "Оценить нельзя", "Bu sizning e'loningiz emas": "Это не ваше объявление", "Bu sizning e'loningiz": "Это ваше объявление", "Bugun juda ko'p shikoyat yubordingiz": "Сегодня вы отправили слишком много жалоб",
    "Chegirma faqat faol e'longa qo'yiladi": "Скидку можно установить только на активное объявление", "Chegirma uchun narxni kiriting": "Для скидки укажите цену",
    "E'lon allaqachon TOPda": "Объявление уже в ТОПе", "E'lon moderator tekshiruvida": "Объявление на проверке у модератора", "E'lon muddati tugagan": "Срок объявления истёк",
    "E'lon topilmadi yoki muddati tugagan": "Объявление не найдено или срок истёк", "E'lon topilmadi": "Объявление не найдено", "Eski narx haddan tashqari katta": "Старая цена слишком велика",
    "Eski narx hozirgi narxdan yuqori bo'lishi kerak": "Старая цена должна быть выше текущей", "Faqat JPG, PNG yoki WEBP": "Только JPG, PNG или WEBP", "Faqat faol e'lonni TOPga chiqarish mumkin": "В ТОП можно поднять только активное объявление",
    "Faqat moderatorlar uchun": "Только для модераторов", "Foydalanuvchi bloklanmagan": "Пользователь не заблокирован", "Foydalanuvchi topilmadi": "Пользователь не найден",
    "Juda ko'p urinish, birozdan keyin qayta urining": "Слишком много попыток, повторите позже", "Kategoriya topilmadi": "Категория не найдена", "Kategoriyani tanlang": "Выберите категорию",
    "Kirish havolasi eskirgan, qaytadan urinib ko'ring": "Ссылка для входа устарела, попробуйте снова", "Kod eskirgan yoki ishlatilgan": "Код устарел или уже использован", "Savat to'lgan (100 ta)": "Корзина заполнена (100 шт.)",
    "Moderatorni bloklab bo'lmaydi": "Модератора заблокировать нельзя", "Muddati tugagan e'lonni «Yangilash» orqali qayta joylang": "Объявление с истёкшим сроком разместите заново через «Продлить»",
    "O'z e'loningizga shikoyat qilib bo'lmaydi": "Нельзя пожаловаться на своё объявление", "O'z e'loningizni savatga qo'sha olmaysiz": "Нельзя добавить своё объявление в корзину",
    "O'zingizga baho qo'ya olmaysiz": "Нельзя оценить самого себя", "O'zingizni kuzata olmaysiz": "Нельзя подписаться на себя", "Rasm hajmi 5 MB dan oshmasin": "Размер фото не более 5 МБ", "Ruxsat yo'q": "Нет доступа",
    "Sessiya tugagan, qayta kiring": "Сессия истекла, войдите снова", "Siz bu e'longa allaqachon shikoyat qilgansiz": "Вы уже жаловались на это объявление", "Sotilgan e'lonni yangilab bo'lmaydi": "Проданное объявление продлить нельзя",
    "Sotuvchi topilmadi": "Продавец не найден", "Sotuvchining Telegram username'i yo'q, u bilan bog'lanib bo'lmaydi": "У продавца нет Telegram username, связаться с ним нельзя",
    "Telegram bot hali sozlanmagan": "Telegram-бот ещё не настроен", "Telegram imzosi noto'g'ri": "Неверная подпись Telegram", "Telegram ma'lumoti noto'g'ri": "Неверные данные Telegram",
    "Telegram orqali kiring": "Войдите через Telegram", "Telegram sessiyasi eskirgan, ilovani qayta oching": "Сессия Telegram устарела, откройте приложение заново",
    "E'lon berish uchun Telegramda username o'rnating (Sozlamalar → Username), so'ng qayta kiring": "Чтобы подавать объявления, задайте username в Telegram (Настройки → Username) и войдите заново",
    "Izoh (ixtiyoriy)": "Комментарий (необязательно)", "Narx, to'lov turi va yetkazib berishni sotuvchi bilan o'zingiz kelishasiz. Mahsulotni ko'rmasdan oldindan to'lov qilmang.": "Цену, способ оплаты и доставку вы согласуете с продавцом сами. Не платите заранее, не увидев товар.",
    "Xaridorlar sizga Telegramda": "Покупатели напишут вам в Telegram", "orqali yozadi. Narx, to'lov va yetkazib berishni ular bilan o'zingiz kelishasiz.": "Цену, оплату и доставку вы согласуете с ними сами.",
    "Narx ko'rsatilsa e'lon narx solishtirishda qatnashadi. 0 = «Kelishiladi»": "Если цена указана, объявление участвует в сравнении цен. 0 = «Договорная»",
    "Hali sharh yo'q. Sotuvchiga yozgan xaridorlar baho qoldira oladi.": "Отзывов пока нет. Оценить продавца могут покупатели, которые ему написали.", "E'lonlari": "Объявления", "O'zbekcha": "O'zbekcha",
    "Buyurtma berish": "Заказать", "O'chirish": "Удалить", "Sozlamalar (til)": "Настройки (язык)", "Rasmni kattalashtirish": "Увеличить фото", "Kattalashtirish": "Приблизить", "Kichraytirish": "Отдалить", "Yopish": "Закрыть", "Oldingi rasm": "Предыдущее фото", "Keyingi rasm": "Следующее фото", "Rasm": "Фото", "Kamaytirish": "Уменьшить", "Ko'paytirish": "Увеличить количество", "Savatda yo'q": "Нет в корзине",
    "Salom, ": "Здравствуйте, ", "Hamyoningiz:": "Ваш кошелёк:", "E'lon joylash": "Разместить объявление", "Balans va TOP": "Баланс и ТОП", "Sizning e'lonlaringiz": "Ваши объявления", "Faol": "Активные", "Nofaol": "Неактивные", "Bo'limlar": "Разделы", "Sevimlilar": "Избранное", "E'lonlarim": "Мои объявления", "ID ni nusxalash": "Скопировать ID", "ID nusxalandi": "ID скопирован", "Faol e'lonlar": "Активные объявления", "Nofaol e'lonlar": "Неактивные объявления", "Sotilgan, muddati tugagan yoki tekshiruvdagi e'lonlar.": "Проданные, с истёкшим сроком или на проверке.", "Bu yerda hozircha e'lon yo'q.": "Здесь пока нет объявлений.",
    "Bildirishnomalar": "Уведомления", "Hozircha bildirishnoma yo'q.": "Пока нет уведомлений.", "Sotuvchilarni kuzatsangiz, ularning yangi e'lonlari shu yerda ko'rinadi.": "Подпишитесь на продавцов, и их новые объявления появятся здесь.", "Kuzatayotgan sotuvchilarning yangi e'lonlari va aksiyalari, sotuvchiga qiziqish, baholar, balans va saytdan xabarlar.": "Новые объявления и акции продавцов, на которых вы подписаны, интерес к вашим объявлениям, оценки, баланс и сообщения сайта.", "yangi": "новое",
    "Hamma foydalanuvchilarga xabar yuborish": "Отправить сообщение всем пользователям", "Sarlavha": "Заголовок", "Matn (ixtiyoriy)": "Текст (необязательно)", "Havola (ixtiyoriy, masalan #/cart)": "Ссылка (необязательно, например #/cart)", "Yuborish": "Отправить",
    "E'lon muddati tugayapti": "Срок объявления заканчивается", "E'lon muddati tugadi": "Срок объявления истёк", "Balans to'ldirildi": "Баланс пополнен", "E'lon tekshiruvga olindi": "Объявление взято на проверку", "Xaridor sizni baholadi": "Покупатель оценил вас",
    "Toshkent shahri": "Ташкент (город)", "Toshkent viloyati": "Ташкентская область", "Andijon": "Андижан", "Buxoro": "Бухара", "Farg'ona": "Фергана", "Jizzax": "Джизак", "Xorazm": "Хорезм", "Namangan": "Наманган", "Navoiy": "Навои", "Qashqadaryo": "Кашкадарья", "Qoraqalpog'iston": "Каракалпакстан", "Samarqand": "Самарканд", "Sirdaryo": "Сырдарья", "Surxondaryo": "Сурхандарья",
    "Viloyat": "Область", "Tuman": "Район", "Barcha viloyatlar": "Все области", "Barcha tumanlar": "Все районы", "Tumanni tanlang": "Выберите район", "Tumanni tanlang (ixtiyoriy)": "Выберите район (необязательно)", "Joylashuv": "Местоположение", "Tahrirlash": "Редактировать", "E'lonni tahrirlash": "Редактирование объявления", "Saqlash": "Сохранить", "Bekor qilish": "Отмена", "Joriy rasmlar": "Текущие фото", "Yangi rasmlar qo'shish": "Добавить новые фото", "Rasm yo'q": "Нет фото", "Rasm o'chirilsinmi?": "Удалить фото?", "Rasm o'chirildi": "Фото удалено", "O'zgarishlar saqlandi": "Изменения сохранены", "Bu sizning e'loningiz emas": "Это не ваше объявление", "Boshqarish (yangilash, TOP, chegirma)": "Управление (продление, ТОП, скидка)", "Jami 8 tagacha, JPG, PNG yoki WEBP, har biri 5 MB gacha": "Всего до 8 фото, JPG, PNG или WEBP, до 5 МБ каждое", "Profil rasmi va banner": "Фото профиля и баннер", "Banner yo'q": "Баннера нет", "Rasm qo'yish": "Загрузить фото", "Rasmni almashtirish": "Заменить фото", "Rasmni olib tashlash": "Удалить фото", "Banner qo'yish": "Загрузить баннер", "Bannerni almashtirish": "Заменить баннер", "Bannerni olib tashlash": "Удалить баннер", "Rasm va banner qo'yish": "Загрузить фото и баннер", "Rasm va bannerni o'zgartirish": "Изменить фото и баннер", "Rasm kvadrat shaklida, banner uzun (4:1, YouTube kabi) bo'lib markazdan kesiladi. Eng muhim qismni o'rtaga joylang.": "Фото обрезается по центру до квадрата, баннер — до широкого формата 4:1 (как на YouTube). Важное расположите посередине.", "Profil rasmi yangilandi": "Фото профиля обновлено", "Banner yangilandi": "Баннер обновлён", "Olib tashlandi": "Удалено", "Rasmni o'qib bo'lmadi": "Не удалось прочитать изображение", "Talab va takliflar": "Пожелания и предложения", "Murojaat turi": "Тип обращения", "Xato": "Ошибка", "Taklif": "Предложение", "Shikoyat": "Жалоба", "Savol": "Вопрос", "🐞 Xato": "🐞 Ошибка", "💡 Taklif": "💡 Предложение", "⚠️ Shikoyat": "⚠️ Жалоба", "❓ Savol": "❓ Вопрос", "Xabaringiz": "Ваше сообщение", "Yuborish": "Отправить", "Mening murojaatlarim": "Мои обращения", "Hali murojaat yubormagansiz.": "Вы ещё не отправляли обращений.", "Kutilmoqda": "Ожидает", "Ko'rib chiqildi": "Рассмотрено", "Hal qilindi": "Решено", "Javob:": "Ответ:", "Javob (ixtiyoriy)": "Ответ (необязательно)", "Javob berish va yopish": "Ответить и закрыть", "Javobsiz qoldirish": "Оставить без ответа", "Murojaat yo'q.": "Обращений нет.", "Rahmat! Murojaatingiz yuborildi": "Спасибо! Обращение отправлено", "Saqlandi": "Сохранено", "Saytdagi kamchilik, xato yoki fikringizni yozing. Moderatorlar ko'rib chiqadi, javob bildirishnomada keladi.": "Напишите о недостатке, ошибке или своё мнение о сайте. Модераторы рассмотрят, ответ придёт в уведомления.", "Nima bo'ldi yoki nimani yaxshilash kerak? Xato bo'lsa, qaysi sahifada va nima qilganingizni yozing.": "Что случилось или что улучшить? Если это ошибка, укажите страницу и ваши действия.", "Murojaatingizga javob keldi": "Пришёл ответ на ваше обращение",
    "Chegirma muddati 1 dan 30 kungacha": "Срок скидки от 1 до 30 дней", "Eng ko'pi bilan 8 ta rasm": "Не более 8 фото", "Hozircha yangilash shart emas: muddati tugashiga 7 kundan ko'p qolgan": "Пока продлевать не нужно: до окончания срока больше 7 дней",
    "E'lon moderator tekshiruvida, uni faollashtirib bo'lmaydi": "Объявление на проверке у модератора, активировать его нельзя",
  };
  // matn ichida raqamlar bo'lgan hollar
  const R = [
    [/^Jami: (\d+) ta, (\d+) dona$/, m => `Итого: ${m[1]} поз., ${m[2]} ед.`],
    [/^Buyurtma (\d+) ta sotuvchiga yuborildi$/, m => `Заказ отправлен ${m[1]} продавцам`],
    [/^(.+): (\d+) ta, (\d+) dona(, .+)?$/, m => `${m[1]}: ${m[2]} шт., ${m[3]} ед.${(m[4] || '').replace(" so'm", ' сум')}`],
    [/^(\d+) kun qoldi$/, m => `Осталось ${m[1]} дн.`],
    [/^Aksiya: (\d+) kun qoldi$/, m => `Акция: осталось ${m[1]} дн.`],
    [/^Chegirma: (\d+) kun qoldi$/, m => `Скидка: осталось ${m[1]} дн.`],
    [/^(\d+) kun$/, m => `${m[1]} дн.`],
    [/^(\d+) kun — (.+) so'm$/, m => `${m[1]} дн. — ${m[2]} сум`],
    [/^(\d+) ta rasm$/, m => `${m[1]} фото`], [/^(\d+) ta$/, m => `${m[1]} шт.`],
    [/^(\d+) daqiqa oldin$/, m => `${m[1]} мин. назад`], [/^(\d+) soat oldin$/, m => `${m[1]} ч. назад`],
    [/^(\d+) ko'rish$/, m => `${m[1]} просмотров`], [/^(\d+) ta e'lon$/, m => `${m[1]} объявл.`], [/^(\d+) ta baho$/, m => `${m[1]} оценок`], [/^\((\d+) ta baho\)$/, m => `(${m[1]} оценок)`],
    [/^kuzatuvchi · Telegram akkaunti tasdiqlangan · (\S+) dan$/, m => `подписчиков · Telegram-аккаунт подтверждён · с ${m[1]}`],
    [/^kuzatuvchi · (\d+) ta faol e'lon · (\S+) dan$/, m => `подписчиков · активных объявлений: ${m[1]} · с ${m[2]}`],
    [/^(\d+) kuzatuvchi · (\d+) ta faol e'lon · (\S+) dan$/, m => `${m[1]} подписчиков · активных объявлений: ${m[2]} · с ${m[3]}`],
    [/^Taqqoslash uchun shu toifada \((.+), (yangi|ishlatilgan)\) kamida 3 ta boshqa e'lon kerak\.$/, m => `Для сравнения в этой категории (${tr(m[1])}, ${m[2] === 'yangi' ? 'новые' : 'б/у'}) нужно не менее 3 других объявлений.`],
    [/^TOP: (.+?) so'm\/kun, (\d+)–(\d+) kunga\. E'lon «yangi» tartibida eng tepada va «TOP» belgisi bilan ko'rinadi\.\s*Balansni to'ldirish uchun moderatorga Telegramda yozing\.$/, m => `ТОП: ${m[1]} сум/день, на ${m[2]}–${m[3]} дн. Объявление показывается выше всех в порядке «новые» и с пометкой «ТОП». Чтобы пополнить баланс, напишите модератору в Telegram.`],
    [/^Salom, (.+)!$/, m => `Здравствуйте, ${m[1]}!`],
    [/^Bildirishnomalar, (\d+) ta yangi$/, m => `Уведомления, новых: ${m[1]}`],
    [/^(.+) yangi e'lon qo'ydi$/, m => `${m[1]} разместил(а) новое объявление`], [/^(.+) e'loningiz bilan qiziqdi$/, m => `${m[1]} заинтересовался(лась) вашим объявлением`],
    [/^(.+): aksiya!$/, m => `${m[1]}: акция!`], [/^(.+) sizni kuzata boshladi$/, m => `${m[1]} подписался(лась) на вас`], [/^Yangi baho: (\d) ★$/, m => `Новая оценка: ${m[1]} ★`],
    [/^«(.+)» endi ko'rsatilmayapti\. Yangilasangiz qaytadan chiqadi\.$/, m => `«${m[1]}» больше не показывается. После продления появится снова.`],
    [/^«(.+)» shikoyatlar sababli vaqtincha yashirildi\.$/, m => `«${m[1]}» временно скрыто из-за жалоб.`],
    [/^(.+) · (\d[\d\u00a0 ]*) so'm$/, m => `${m[1]} · ${m[2]} сум`],
    [/^Murojaat (\d+)$/, m => `Обращение ${m[1]}`], [/^(\d+)-rasmni o'chirish$/, m => `Удалить фото ${m[1]}`], [/^Rasm (\d+)$/, m => `Фото ${m[1]}`], [/^Tahrirlash: (.+)$/, m => `Редактировать: ${m[1]}`],
    [/^Miqdor: (.+)$/, m => `Количество: ${tr(m[1])}`],
    [/^(\d+) ta shikoyat$/, m => `Жалоб: ${m[1]}`], [/^(\d+) kuzatuvchi$/, m => `${m[1]} подписчиков`], [/^kuzatuvchi$/, () => 'подписчиков'], [/^ta faol e'lon$/, () => 'активных объявлений'],
    [/^O'rtachadan −(\d+)%$/, m => `Ниже средней на ${m[1]}%`],
    [/^Siz qidirgan: (.+)$/, m => `Вы искали: ${m[1]}`], [/^Hammasi · (.+)$/, m => `Все · ${tr(m[1])}`],
    [/^(.+): sevimli kategoriya$/, m => `${tr(m[1])}: избранная категория`],
    [/^Eski narx (.+)$/, m => `Старая цена ${m[1]}`], [/^(.+), bosh sahifa$/, m => `${m[1]}, главная`],
    [/^(.+), (\d+)\/(\d+) rasm$/, m => `${m[1]}, фото ${m[2]}/${m[3]}`], [/^(\d+)-rasmni ko'rsatish$/, m => `Показать фото ${m[1]}`], [/^(\d+)-sahifa$/, m => `Страница ${m[1]}`],
    [/^(\d+) yulduz$/, m => `${m[1]} из 5`], [/^Tanlangan rasm (\d+)$/, m => `Выбранное фото ${m[1]}`],
    [/^Savatdan olib tashlash: (.+)$/, m => `Убрать из корзины: ${m[1]}`], [/^Muddati tugashiga (\d+) kun qoldi\.?$/, m => `До окончания срока осталось дней: ${m[1]}.`],
    [/^Balansdan (.+) yechiladi\. E'lon (\d+) kunga TOPga chiqarilsinmi\?$/, m => `С баланса спишется ${m[1].replace(/ so'm$/, ' сум')}. Поднять объявление в ТОП на ${m[2]} дн.?`],
    [/^Balans yetarli emas: kerak (.+) so'm, sizda (.+) so'm$/, m => `Недостаточно средств: нужно ${m[1]} сум, у вас ${m[2]} сум`],
    [/^Xush kelibsiz, (.+)$/, m => `Добро пожаловать, ${m[1]}`], [/^(.+) \| (.+)$/, m => `${tr(m[1])} | ${m[2]}`],
    [/^(\S+): avtomobil, skuter, velosiped, asbob-uskunalar$/, m => `${m[1]}: автомобили, скутеры, велосипеды, инструменты`],
    [/^(\d+) so'm$/, m => `${m[1]} сум`], [/^(.+) so'm$/, m => `${m[1].replace(/so'm/g, 'сум')} сум`],
  ];
  function tr(s) {
    const k = s.trim(); if (!k) return s;
    let v = D[k];
    if (v === undefined) for (const [re, f] of R) { const m = k.match(re); if (m) { v = f(m); break; } }
    if (v === undefined && k.includes(' · ')) { const p = k.split(' · '), q = p.map(x => tr(x)); if (q.some((x, i) => x !== p[i])) v = q.join(' · '); }
    return v === undefined ? s : s.replace(k, v);
  }
  window.__tr = tr;
  const ATTRS = ['placeholder', 'aria-label', 'title', 'alt'];
  const fixAttr = (n, a) => { const o = n.getAttribute(a); if (o) { const v = tr(o); if (v !== o) n.setAttribute(a, v); } };
  function walk(n) {
    if (n.nodeType === 3) { const v = tr(n.nodeValue); if (v !== n.nodeValue) n.nodeValue = v; return; }
    if (n.nodeType !== 1 || n.tagName === 'SCRIPT' || n.tagName === 'STYLE') return;
    for (const a of ATTRS) if (n.hasAttribute(a)) fixAttr(n, a);
    n.childNodes.forEach(walk);
  }
  new MutationObserver(ms => {
    for (const m of ms) {
      if (m.type === 'childList') m.addedNodes.forEach(walk);
      else if (m.type === 'characterData') { const v = tr(m.target.nodeValue); if (v !== m.target.nodeValue) m.target.nodeValue = v; }
      else if (m.type === 'attributes') fixAttr(m.target, m.attributeName);
    }
  }).observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  const _confirm = window.confirm.bind(window); window.confirm = m => _confirm(tr(String(m)));
  walk(document.documentElement);
})();
