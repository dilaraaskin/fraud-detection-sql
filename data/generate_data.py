"""
generate_data.py
-----------------
Ödeme (POS) işlemleri için sentetik bir veri seti üretir.
Amaç: Gerçekçi, etiketli (is_fraud) bir işlem tablosu oluşturup
sql/ klasöründeki kural bazlı fraud tespiti sorgularını test edebilmek.

Not: Bu veri tamamen sentetiktir, gerçek hiçbir kişi/kart/işyeri verisi
içermez. Fraud oranı ve kalıpları, ödeme sektöründe sık görülen
tipik senaryolara (kart testi, ülke uyumsuzluğu, gece yarısı yüksek
tutar, manuel giriş) göre kurgulanmıştır.
"""

import sqlite3
import random
from datetime import datetime, timedelta

random.seed(42)

N_MERCHANTS = 60
N_CARDS = 900
N_NORMAL_TX = 7000
N_FRAUD_CARD_TESTING_RINGS = 25      # kart testi senaryosu sayısı
N_FRAUD_COUNTRY_MISMATCH = 90
N_FRAUD_NIGHT_HIGH_AMOUNT = 70
N_FRAUD_MANUAL_HIGH_AMOUNT = 60

CATEGORIES = ["Market", "Restoran", "Giyim", "Elektronik", "Eczane", "Kuyumcu", "Akaryakıt", "E-ticaret"]
COUNTRIES = ["TR"] * 20 + ["DE", "NL", "GB", "US", "RU", "AE"]  # çoğunlukla TR, birkaç yabancı
ENTRY_MODES = ["chip"] * 5 + ["temassız"] * 4 + ["manuel"]      # manuel az görülür (normalde)

START = datetime(2026, 1, 1, 0, 0, 0)
END = datetime(2026, 3, 31, 23, 59, 59)


def random_time():
    delta = END - START
    seconds = random.randint(0, int(delta.total_seconds()))
    return START + timedelta(seconds=seconds)


def business_hour_time():
    """Çoğu normal işlem gündüz/akşam saatlerinde olur (08:00-23:00)."""
    t = random_time()
    hour = random.choices(range(24), weights=[1]*8 + [6]*15 + [1], k=1)[0]
    return t.replace(hour=hour, minute=random.randint(0, 59), second=random.randint(0, 59))


merchants = [
    {"merchant_id": i, "category": random.choice(CATEGORIES), "terminal_country": "TR"}
    for i in range(1, N_MERCHANTS + 1)
]

cards = []
for i in range(1, N_CARDS + 1):
    home_country = random.choices(["TR", "DE", "NL", "GB", "US"], weights=[92, 3, 2, 2, 1])[0]
    cards.append({
        "card_id": f"CARD{i:05d}",
        "bin": f"{random.randint(400000, 599999)}",
        "home_country": home_country,
    })

rows = []
tx_id = 1


def add_tx(card, merchant, ts, amount, entry_mode, terminal_country, is_fraud, fraud_type=None):
    global tx_id
    rows.append({
        "transaction_id": tx_id,
        "card_id": card["card_id"],
        "card_bin": card["bin"],
        "card_country": card["home_country"],
        "merchant_id": merchant["merchant_id"],
        "merchant_category": merchant["category"],
        "terminal_country": terminal_country,
        "transaction_time": ts.strftime("%Y-%m-%d %H:%M:%S"),
        "amount": round(amount, 2),
        "entry_mode": entry_mode,
        "is_fraud": is_fraud,
        "fraud_type": fraud_type,
    })
    tx_id += 1


# ---- 1) Normal (meşru) işlemler ----
category_avg = {
    "Market": 250, "Restoran": 300, "Giyim": 600, "Elektronik": 4500,
    "Eczane": 150, "Kuyumcu": 9000, "Akaryakıt": 800, "E-ticaret": 700,
}

for _ in range(N_NORMAL_TX):
    card = random.choice(cards)
    merchant = random.choice(merchants)
    avg = category_avg[merchant["category"]]
    amount = max(10, random.gauss(avg, avg * 0.35))
    entry_mode = random.choice(ENTRY_MODES)
    ts = business_hour_time()
    # kartın kendi ülkesiyle terminal ülkesi çoğunlukla aynı; nadiren meşru turist işlemi
    terminal_country = card["home_country"] if random.random() > 0.03 else "TR"
    add_tx(card, merchant, ts, amount, entry_mode, terminal_country, is_fraud=0)

# ---- 2) Kart testi (card testing) halkaları ----
# Bir kart, kısa süre içinde birçok farklı işyerinde küçük tutarlı işlemler dener.
for _ in range(N_FRAUD_CARD_TESTING_RINGS):
    card = random.choice(cards)
    base_ts = random_time()
    n_attempts = random.randint(4, 9)
    for k in range(n_attempts):
        merchant = random.choice(merchants)
        ts = base_ts + timedelta(seconds=random.randint(10, 480) * (k + 1) // n_attempts + k * 20)
        amount = random.uniform(1, 25)  # küçük "test" tutarları
        add_tx(card, merchant, ts, amount, "manuel", "TR", is_fraud=1, fraud_type="kart_testi")

# ---- 3) Ülke uyumsuzluğu ----
for _ in range(N_FRAUD_COUNTRY_MISMATCH):
    card = random.choice([c for c in cards if c["home_country"] == "TR"])
    merchant = random.choice(merchants)
    ts = random_time()
    amount = random.uniform(2000, 15000)
    foreign_country = random.choice(["RU", "AE", "US", "NG", "VN"])
    add_tx(card, merchant, ts, amount, random.choice(["manuel", "chip"]), foreign_country,
           is_fraud=1, fraud_type="ulke_uyumsuzlugu")

# ---- 4) Gece yarısı yüksek tutar ----
for _ in range(N_FRAUD_NIGHT_HIGH_AMOUNT):
    card = random.choice(cards)
    merchant = random.choice(merchants)
    avg = category_avg[merchant["category"]]
    ts = random_time().replace(hour=random.randint(1, 4), minute=random.randint(0, 59))
    amount = avg * random.uniform(4, 9)  # ortalamanın 4-9 katı
    add_tx(card, merchant, ts, amount, random.choice(ENTRY_MODES), card["home_country"],
           is_fraud=1, fraud_type="gece_yuksek_tutar")

# ---- 5) Manuel giriş + yüksek tutar ----
for _ in range(N_FRAUD_MANUAL_HIGH_AMOUNT):
    card = random.choice(cards)
    merchant = random.choice(merchants)
    avg = category_avg[merchant["category"]]
    ts = business_hour_time()
    amount = avg * random.uniform(3, 6)
    add_tx(card, merchant, ts, amount, "manuel", card["home_country"],
           is_fraud=1, fraud_type="manuel_yuksek_tutar")

random.shuffle(rows)
for i, r in enumerate(rows, start=1):
    r["transaction_id"] = i

# ---- SQLite'a yaz ----
conn = sqlite3.connect("transactions.db")
cur = conn.cursor()
cur.execute("DROP TABLE IF EXISTS transactions")
cur.execute("""
CREATE TABLE transactions (
    transaction_id INTEGER PRIMARY KEY,
    card_id TEXT,
    card_bin TEXT,
    card_country TEXT,
    merchant_id INTEGER,
    merchant_category TEXT,
    terminal_country TEXT,
    transaction_time TEXT,
    amount REAL,
    entry_mode TEXT,
    is_fraud INTEGER,
    fraud_type TEXT
)
""")
cur.executemany(f"""
INSERT INTO transactions VALUES (
    :transaction_id, :card_id, :card_bin, :card_country, :merchant_id,
    :merchant_category, :terminal_country, :transaction_time, :amount,
    :entry_mode, :is_fraud, :fraud_type
)
""", rows)
conn.commit()

n_total = len(rows)
n_fraud = sum(r["is_fraud"] for r in rows)
print(f"Toplam işlem: {n_total}")
print(f"Fraud işlem: {n_fraud} (%{n_fraud/n_total*100:.2f})")
print("transactions.db oluşturuldu.")
conn.close()
