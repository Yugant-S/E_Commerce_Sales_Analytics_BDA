"""
generate_data.py
Generates a realistic synthetic e-commerce sales dataset (sales.csv).
Run this once before spark_processing.py.
"""

import csv
import random
from datetime import datetime, timedelta
import os

# ── Configuration ──────────────────────────────────────────────────────────────
ROWS        = 8000
OUTPUT_PATH = "data/sales.csv"
SEED        = 42
random.seed(SEED)

# ── Reference data ─────────────────────────────────────────────────────────────
PRODUCTS = {
    "Electronics": [
        ("iPhone 15",        75000), ("Samsung Galaxy S24",  65000),
        ("OnePlus 12",       55000), ("MacBook Air M2",     115000),
        ("Dell XPS 13",      95000), ("Sony WH-1000XM5",    28000),
        ("boAt Rockerz 550", 2500),  ("JBL Flip 6",          9000),
        ("iPad Pro 11",      82000), ("Mi Smart TV 43",     30000),
    ],
    "Clothing": [
        ("Levi's 511 Jeans",  3500), ("Allen Solly Shirt",  2200),
        ("Nike Air Max 270", 12000), ("Adidas Ultraboost",  14000),
        ("H&M Hoodie",        2800), ("Zara Blazer",         6500),
        ("Peter England Suit",8500), ("Fabindia Kurta",      1800),
        ("Puma Track Pants",  3200), ("W Ethnic Dress",      2600),
    ],
    "Home & Kitchen": [
        ("Prestige Cooker 5L", 2200), ("Philips Air Fryer",  8000),
        ("Dyson V11 Vacuum",  45000), ("Bajaj Mixer Grinder", 3500),
        ("Milton Casserole",    900), ("Borosil Glass Set",   1500),
        ("IFB Microwave",     12000), ("Pigeon Induction",    3000),
        ("Cello Water Bottle",  450), ("Hawkins Cookware",    4000),
    ],
    "Books": [
        ("Atomic Habits",       499), ("The Alchemist",       299),
        ("Rich Dad Poor Dad",   399), ("Wings of Fire",       250),
        ("Zero to One",         599), ("Deep Work",           449),
        ("Ikigai",              350), ("The Psychology of Money", 499),
        ("Can't Hurt Me",       550), ("Sapiens",             699),
    ],
    "Sports": [
        ("Yonex Badminton Racket", 1800), ("Nivia Football",    1200),
        ("Cosco Cricket Set",      3500), ("Adidas Yoga Mat",   1500),
        ("Decathlon Cycle 26\"",  12000), ("Speedo Goggles",     800),
        ("Champion Dumbbells 5kg", 600),  ("Reebok Running Shoes", 5500),
        ("SG Cricket Bat",        3800),  ("Vector Skipping Rope",  350),
    ],
    "Beauty": [
        ("Lakme Foundation",     650), ("Maybelline Mascara",  550),
        ("L'Oreal Serum",       1200), ("Biotique Shampoo",    450),
        ("The Ordinary Niacinamide", 900), ("Mamaearth Sunscreen", 350),
        ("Gillette Fusion Razor",  800), ("Forest Essentials Cream", 2200),
        ("Plum Face Wash",        380), ("WOW Vitamin C",       650),
    ],
}

CITIES = [
    "Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Lucknow",
    "Surat", "Nagpur", "Indore", "Bhopal", "Patna",
    "Visakhapatnam", "Vadodara", "Coimbatore", "Kochi", "Chandigarh",
]

# Weight cities toward metro areas
CITY_WEIGHTS = [
    14, 13, 12, 10, 9, 8, 7, 5, 4, 4,
     3,  3,  3,  2,  2,  2,  2,  2,  2,  2,
]

# Date range: Jan 2023 – Dec 2024
START_DATE = datetime(2023, 1, 1)
END_DATE   = datetime(2024, 12, 31)
DATE_SPAN  = (END_DATE - START_DATE).days

def random_date() -> str:
    return (START_DATE + timedelta(days=random.randint(0, DATE_SPAN))).strftime("%Y-%m-%d")

def make_customer_id() -> str:
    return f"CUST{random.randint(1000, 4999):04d}"

# ── Generate rows ──────────────────────────────────────────────────────────────
os.makedirs("data", exist_ok=True)
os.makedirs("processed", exist_ok=True)

all_categories = list(PRODUCTS.keys())

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["OrderID", "CustomerID", "Product", "Category",
                     "Price", "Quantity", "City", "Date"])

    for i in range(1, ROWS + 1):
        order_id    = f"ORD{i:05d}"
        customer_id = make_customer_id()
        category    = random.choice(all_categories)
        product, base_price = random.choice(PRODUCTS[category])

        # Add ±10 % price jitter
        price    = round(base_price * random.uniform(0.90, 1.10), 2)
        quantity = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 12, 8, 5])[0]

        # Introduce ~2 % missing values across Price and Quantity
        if random.random() < 0.02:
            price = ""
        if random.random() < 0.02:
            quantity = ""

        city = random.choices(CITIES, weights=CITY_WEIGHTS)[0]
        date = random_date()

        writer.writerow([order_id, customer_id, product, category,
                         price, quantity, city, date])

print(f"✅  Generated {ROWS} rows → {OUTPUT_PATH}")