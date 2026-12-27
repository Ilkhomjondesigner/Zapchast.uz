import os
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("DB_PATH", BASE / "zapchast.db"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE / "uploads"))
# Sotuvchi hujjatlari (YTT/MCHJ): ochiq /uploads papkasidan ALOHIDA, faqat moderatorga beriladi. Railway'da /data/private_docs
DOCS_DIR = Path(os.getenv("DOCS_DIR", UPLOAD_DIR.parent / "private_docs"))

# (slug, nom, ota-kategoriya slug). Tartib: sayt sarlavhasidagi guruhlar tartibi shu.
CATEGORIES = [
    ("avtozapchast", "Avtomobil", None),     # slug eski bazalar bilan mos qolishi uchun o'zgarmagan
    ("dvigatel", "Dvigatel va uzatmalar qutisi", "avtozapchast"),
    ("tormoz", "Tormoz tizimi", "avtozapchast"),
    ("osma", "Osma (podveska) va rul", "avtozapchast"),
    ("kuzov", "Kuzov va optika", "avtozapchast"),
    ("elektr", "Elektr jihozlari va akkumulyator", "avtozapchast"),
    ("shina", "Shina va disklar", "avtozapchast"),
    ("moy", "Moy va suyuqliklar", "avtozapchast"),
    ("salon", "Salon va aksessuarlar", "avtozapchast"),
    ("skuter", "Skuter", None),
    ("skuter-dvigatel", "Dvigatel va variator", "skuter"),
    ("skuter-tormoz", "Tormoz tizimi", "skuter"),
    ("skuter-elektr", "Elektr va akkumulyator", "skuter"),
    ("skuter-shina", "Shina va disklar", "skuter"),
    ("skuter-kuzov", "Kuzov va plastik", "skuter"),
    ("skuter-moy", "Moy va filtrlar", "skuter"),
    ("velosiped", "Velosiped", None),
    ("velosipedlar", "Velosipedlar", "velosiped"),
    ("velo-qismlar", "Velosiped ehtiyot qismlari", "velosiped"),
    ("velo-aksessuar", "Velo aksessuarlar va kiyim", "velosiped"),
    ("ehtiyot-qismlar", "Asbob-uskunalar", None),
    ("u-filtr", "Qo'l asboblari", "ehtiyot-qismlar"),
    ("u-akkumulyator", "Elektr asboblari", "ehtiyot-qismlar"),
    ("u-shina", "O'lchov va diagnostika", "ehtiyot-qismlar"),
    ("u-asbob", "Ustaxona jihozlari", "ehtiyot-qismlar"),
    ("u-boshqa", "Boshqa asboblar", "ehtiyot-qismlar"),
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=20)   # baza band bo'lsa, xato bermay navbat kutadi
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA synchronous = NORMAL")   # WAL bilan xavfsiz va tezroq
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    c = get_conn()
    c.execute("PRAGMA journal_mode = WAL")   # o'qish va yozish bir-birini to'smaydi (sozlama faylda saqlanadi)
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL UNIQUE,
            first_name TEXT NOT NULL DEFAULT '',
            last_name TEXT NOT NULL DEFAULT '',
            username TEXT NOT NULL DEFAULT '',
            banned INTEGER NOT NULL DEFAULT 0,
            balance INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        -- Saytga bot orqali kirish: bir martalik nonce, bot tasdiqlaydi
        CREATE TABLE IF NOT EXISTS login_nonces (
            nonce TEXT PRIMARY KEY,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        -- Xaridor sotuvchiga yozmoqchi bo'lganda: bir juftlik uchun bitta yozuv
        CREATE TABLE IF NOT EXISTS leads (
            listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
            buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (listing_id, buyer_id)
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            amount INTEGER NOT NULL,              -- + to'ldirish, - sarflash
            kind TEXT NOT NULL,                   -- topup | top
            listing_id INTEGER,
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_tx_user ON transactions(user_id, id);
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
            comment TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (seller_id, buyer_id)
        );
        CREATE TABLE IF NOT EXISTS follows (
            follower_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            seller_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (follower_id, seller_id)
        );
        CREATE INDEX IF NOT EXISTS idx_follows_seller ON follows(seller_id);
        CREATE TABLE IF NOT EXISTS fav_categories (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
            PRIMARY KEY (user_id, category_id)
        );
        CREATE TABLE IF NOT EXISTS views (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
            viewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, listing_id)
        );
        CREATE TABLE IF NOT EXISTS searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            q TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_searches_user ON searches(user_id, id);
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            parent_id INTEGER REFERENCES categories(id),
            sort INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            category_id INTEGER NOT NULL REFERENCES categories(id),
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            price INTEGER NOT NULL DEFAULT 0,
            condition TEXT NOT NULL DEFAULT 'used',
            brand TEXT NOT NULL DEFAULT '',
            city TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            views INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            refreshed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            warned INTEGER NOT NULL DEFAULT 0,
            top_until TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_listings_cat ON listings(category_id, status);
        -- Shikoyatlar: bir foydalanuvchi bir e'longa bir marta shikoyat qiladi
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
            reporter_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            reason TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'open',
            resolution TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (listing_id, reporter_id)
        );
        CREATE INDEX IF NOT EXISTS idx_reports_open ON reports(status, listing_id);
        -- Bildirishnomalar (sayt ichidagi qo'ng'iroqcha)
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL DEFAULT 'info',
            title TEXT NOT NULL,
            body TEXT NOT NULL DEFAULT '',
            link TEXT NOT NULL DEFAULT '',
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_notif_user ON notifications(user_id, id);
        -- Talab va takliflar
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL DEFAULT 'taklif',
            text TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'new',
            reply TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            replied_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_feedback_user ON feedback(user_id, id);
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
            filename TEXT NOT NULL
        );
        -- Korzina: xaridor tanlab qo'ygan e'lonlar (to'lov yo'q, sotuvchiga Telegramda yoziladi)
        CREATE TABLE IF NOT EXISTS cart (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, listing_id)
        );
        -- Buyurtmalar (savatdan): bir sotuvchiga bitta yozuv, ichida mahsulotlar ro'yxati
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            seller_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            items TEXT NOT NULL DEFAULT '[]',
            total INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_orders_buyer ON orders(buyer_id, id);
        CREATE TABLE IF NOT EXISTS verifications (
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL DEFAULT '',
            org_name TEXT NOT NULL DEFAULT '',
            owner_name TEXT NOT NULL DEFAULT '',
            inn TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            phone TEXT NOT NULL DEFAULT '',
            phone_at TEXT,
            owner_ok INTEGER NOT NULL DEFAULT 0,
            phone_ok INTEGER NOT NULL DEFAULT 0,
            asked_at TEXT,
            checked_by TEXT NOT NULL DEFAULT '',
            checked_at TEXT
        );
        CREATE TABLE IF NOT EXISTS verify_docs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            filename TEXT NOT NULL,
            orig_name TEXT NOT NULL DEFAULT '',
            size INTEGER NOT NULL DEFAULT 0,
            uploaded_by TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_vdocs_user ON verify_docs(user_id);
        CREATE TABLE IF NOT EXISTS favorites (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
            PRIMARY KEY (user_id, listing_id)
        );
        """
    )
    # Eski bazalar uchun yengil migratsiya
    if "banned" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]:
        c.execute("ALTER TABLE users ADD COLUMN banned INTEGER NOT NULL DEFAULT 0")
    if "balance" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]:
        c.execute("ALTER TABLE users ADD COLUMN balance INTEGER NOT NULL DEFAULT 0")
    cols = [r[1] for r in c.execute("PRAGMA table_info(listings)")]
    if "top_until" not in cols:
        c.execute("ALTER TABLE listings ADD COLUMN top_until TEXT")
    if "refreshed_at" not in cols:   # muddat tizimidan oldingi bazalar
        c.execute("ALTER TABLE listings ADD COLUMN refreshed_at TEXT")
        c.execute("UPDATE listings SET refreshed_at = created_at")
    lcols = {r[1] for r in c.execute("PRAGMA table_info(leads)")}
    if "asked" not in lcols:   # baho so'ralganmi (bot eslatmasi bir marta ketadi)
        c.execute("ALTER TABLE leads ADD COLUMN asked INTEGER NOT NULL DEFAULT 0")
    if "old_price" not in cols:   # chegirma: eski narx va tugash vaqti
        c.execute("ALTER TABLE listings ADD COLUMN old_price INTEGER NOT NULL DEFAULT 0")
        c.execute("ALTER TABLE listings ADD COLUMN sale_until TEXT")
    if "district" not in cols:   # tuman
        c.execute("ALTER TABLE listings ADD COLUMN district TEXT NOT NULL DEFAULT ''")
    for old, new in (("Toshkent", "Toshkent shahri"), ("Qarshi", "Qashqadaryo"), ("Nukus", "Qoraqalpog'iston"),
                     ("Urganch", "Xorazm"), ("Termiz", "Surxondaryo"), ("Guliston", "Sirdaryo")):
        c.execute("UPDATE listings SET city=? WHERE city=?", (new, old))   # eski «shahar» qiymatlari -> viloyat
    ucols = {r[1] for r in c.execute("PRAGMA table_info(users)")}
    for col in ("avatar", "banner"):   # profil rasmi va banner (fayl nomi)
        if col not in ucols:
            c.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
    if "safety_ack" not in ucols:   # botda «Ogohlantirish»ni o'qib tasdiqlagan (yangi foydalanuvchilar uchun majburiy)
        c.execute("ALTER TABLE users ADD COLUMN safety_ack INTEGER NOT NULL DEFAULT 0")
        c.execute("UPDATE users SET safety_ack=1")   # eski foydalanuvchilarni bezovta qilmaymiz
    if "verified" not in ucols:   # tasdiqlangan sotuvchi belgisi (galochka), faqat admin beradi
        c.execute("ALTER TABLE users ADD COLUMN verified INTEGER NOT NULL DEFAULT 0")
    tcols = {r[1] for r in c.execute("PRAGMA table_info(transactions)")}
    if "ref_id" not in tcols:   # tuzatish (qaytarish) yozuvi qaysi to'ldirishga tegishli
        c.execute("ALTER TABLE transactions ADD COLUMN ref_id INTEGER")
    ccols = {r[1] for r in c.execute("PRAGMA table_info(cart)")}
    if "qty" not in ccols:   # savatdagi miqdor
        c.execute("ALTER TABLE cart ADD COLUMN qty INTEGER NOT NULL DEFAULT 1")
    if "warned" not in cols:
        c.execute("ALTER TABLE listings ADD COLUMN warned INTEGER NOT NULL DEFAULT 0")
    c.execute("CREATE INDEX IF NOT EXISTS idx_listings_status_ref ON listings(status, refreshed_at)")
    if "sort" not in [r[1] for r in c.execute("PRAGMA table_info(categories)")]:
        c.execute("ALTER TABLE categories ADD COLUMN sort INTEGER NOT NULL DEFAULT 0")
    # Kategoriyalarni har ishga tushishda moslaymiz: yangilari qo'shiladi, nom va tartib yangilanadi (e'lonlar buzilmaydi)
    ids = {r["slug"]: r["id"] for r in c.execute("SELECT id, slug FROM categories")}
    for pos, (slug, name, parent) in enumerate(CATEGORIES):
        if slug in ids:
            c.execute("UPDATE categories SET name=?, sort=?, parent_id=? WHERE id=?", (name, pos, ids.get(parent), ids[slug]))
        else:
            ids[slug] = c.execute("INSERT INTO categories (slug, name, parent_id, sort) VALUES (?,?,?,?)", (slug, name, ids.get(parent), pos)).lastrowid
    c.commit()
    c.close()
