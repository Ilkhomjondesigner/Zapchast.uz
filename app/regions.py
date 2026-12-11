"""O'zbekiston viloyatlari va tumanlari (shaharlar ham tuman qatorida ko'rsatiladi)."""

REGIONS: dict[str, list[str]] = {
    "Toshkent shahri": ["Bektemir", "Chilonzor", "Mirobod", "Mirzo Ulug'bek", "Olmazor", "Sergeli", "Shayxontohur",
                        "Uchtepa", "Yakkasaroy", "Yangihayot", "Yashnobod", "Yunusobod"],
    "Toshkent viloyati": ["Angren shahri", "Bekobod", "Bo'ka", "Bo'stonliq", "Chinoz", "Chirchiq shahri", "Ohangaron",
                          "Olmaliq shahri", "Nurafshon shahri", "Oqqo'rg'on", "Parkent", "Piskent", "Qibray",
                          "Quyi Chirchiq", "Toshkent tumani", "Yangiyo'l", "Yuqori Chirchiq", "Zangiota", "O'rta Chirchiq"],
    "Andijon": ["Andijon shahri", "Xonobod shahri", "Andijon tumani", "Asaka", "Baliqchi", "Bo'z", "Buloqboshi",
                "Izboskan", "Jalaquduq", "Xo'jaobod", "Qo'rg'ontepa", "Marhamat", "Oltinko'l", "Paxtaobod",
                "Shahrixon", "Ulug'nor"],
    "Buxoro": ["Buxoro shahri", "Kogon shahri", "Buxoro tumani", "Vobkent", "G'ijduvon", "Jondor", "Kogon tumani",
               "Olot", "Peshku", "Romitan", "Shofirkon", "Qorako'l", "Qorovulbozor"],
    "Farg'ona": ["Farg'ona shahri", "Marg'ilon shahri", "Qo'qon shahri", "Quvasoy shahri", "Beshariq", "Bog'dod",
                 "Buvayda", "Dang'ara", "Farg'ona tumani", "Furqat", "Oltiariq", "O'zbekiston", "Qo'shtepa", "Quva",
                 "Rishton", "So'x", "Toshloq", "Uchko'prik", "Yozyovon"],
    "Jizzax": ["Jizzax shahri", "Arnasoy", "Baxmal", "Do'stlik", "Forish", "G'allaorol", "Sharof Rashidov",
               "Mirzacho'l", "Paxtakor", "Yangiobod", "Zafarobod", "Zarbdor", "Zomin"],
    "Xorazm": ["Urganch shahri", "Xiva shahri", "Bog'ot", "Gurlan", "Xonqa", "Hazorasp", "Xiva tumani", "Qo'shko'pir",
               "Shovot", "Urganch tumani", "Yangiariq", "Yangibozor", "Tuproqqal'a"],
    "Namangan": ["Namangan shahri", "Chortoq", "Chust", "Davlatobod", "Kosonsoy", "Mingbuloq", "Namangan tumani",
                 "Norin", "Pop", "To'raqo'rg'on", "Uchqo'rg'on", "Uychi", "Yangiqo'rg'on"],
    "Navoiy": ["Navoiy shahri", "Zarafshon shahri", "Karmana", "Konimex", "Navbahor", "Nurota", "Qiziltepa", "Tomdi",
               "Uchquduq", "Xatirchi", "Yangirabot"],
    "Qashqadaryo": ["Qarshi shahri", "Shahrisabz shahri", "Chiroqchi", "Dehqonobod", "G'uzor", "Kasbi", "Kitob",
                    "Ko'kdala", "Koson", "Mirishkor", "Muborak", "Nishon", "Qamashi", "Qarshi tumani",
                    "Shahrisabz tumani", "Yakkabog'"],
    "Qoraqalpog'iston": ["Nukus shahri", "Amudaryo", "Beruniy", "Chimboy", "Ellikqal'a", "Kegeyli", "Mo'ynoq",
                         "Nukus tumani", "Qanliko'l", "Qo'ng'irot", "Qorao'zak", "Shumanay", "Taxiatosh",
                         "Taxtako'pir", "To'rtko'l", "Xo'jayli"],
    "Samarqand": ["Samarqand shahri", "Kattaqo'rg'on shahri", "Bulung'ur", "Ishtixon", "Jomboy", "Kattaqo'rg'on tumani",
                  "Narpay", "Nurobod", "Oqdaryo", "Pastdarg'om", "Paxtachi", "Payariq", "Qo'shrabot",
                  "Samarqand tumani", "Toyloq", "Urgut"],
    "Sirdaryo": ["Guliston shahri", "Shirin shahri", "Yangiyer shahri", "Boyovut", "Guliston tumani", "Xovos",
                 "Mirzaobod", "Oqoltin", "Sardoba", "Sayxunobod", "Sirdaryo tumani"],
    "Surxondaryo": ["Termiz shahri", "Angor", "Bandixon", "Boysun", "Denov", "Jarqo'rg'on", "Muzrabot", "Oltinsoy",
                    "Qiziriq", "Qumqo'rg'on", "Sariosiyo", "Sherobod", "Sho'rchi", "Termiz tumani", "Uzun"],
}

# Eski e'lonlarda «shahar» deb saqlangan qiymatlar -> viloyat
LEGACY_CITY = {
    "Toshkent": "Toshkent shahri", "Qarshi": "Qashqadaryo", "Nukus": "Qoraqalpog'iston", "Urganch": "Xorazm",
    "Termiz": "Surxondaryo", "Guliston": "Sirdaryo",
}


def norm_city(city: str) -> str | None:
    """Viloyat nomini tekshiradi (eski qiymatlarni ham qabul qiladi). Noto'g'ri bo'lsa None."""
    city = (city or "").strip()
    city = LEGACY_CITY.get(city, city)
    return city if city in REGIONS else None
