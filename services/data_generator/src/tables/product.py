"""api.product: the products of the online shop."""

import random
import string
from collections import deque

from faker import Faker

from .base import Table

CURRENCY = "USD"
# How many of the newest products visitors browse
BROWSABLE = 200

# Item, lowest and highest price, lowest and highest weight in grams
CATALOG = {
    "electronics": [
        ("Wireless Headphones", 25, 350, 150, 350),
        ("Bluetooth Speaker", 20, 250, 300, 1500),
        ("Mechanical Keyboard", 40, 220, 600, 1300),
        ("Smartwatch", 50, 450, 30, 80),
        ("Power Bank", 15, 90, 180, 500),
        ("4K Monitor", 200, 900, 3500, 8000),
    ],
    "fashion": [
        ("Cotton T-Shirt", 10, 45, 120, 250),
        ("Denim Jacket", 45, 180, 600, 1200),
        ("Leather Belt", 15, 80, 150, 300),
        ("Running Shoes", 45, 200, 450, 900),
        ("Wool Scarf", 15, 90, 100, 300),
        ("Canvas Backpack", 30, 150, 500, 1200),
    ],
    "books": [
        ("Cookbook", 15, 50, 500, 1500),
        ("Mystery Novel", 8, 25, 200, 500),
        ("Travel Guide", 12, 35, 250, 600),
        ("Biography", 12, 40, 350, 900),
        ("Children's Picture Book", 7, 22, 200, 500),
    ],
    "home": [
        ("Ceramic Mug", 6, 30, 250, 500),
        ("Desk Lamp", 20, 130, 700, 2500),
        ("Throw Blanket", 20, 110, 700, 1800),
        ("Chef's Knife", 20, 180, 150, 350),
        ("Storage Basket", 10, 55, 300, 1200),
        ("Cast Iron Skillet", 25, 160, 1800, 3500),
    ],
    "sports": [
        ("Yoga Mat", 15, 100, 900, 2500),
        ("Dumbbell Set", 30, 250, 4000, 20000),
        ("Water Bottle", 8, 45, 150, 500),
        ("Tennis Racket", 35, 260, 250, 350),
        ("Camping Tent", 60, 500, 2000, 7000),
        ("Cycling Helmet", 30, 220, 220, 450),
    ],
}

ADJECTIVES = ["Classic", "Compact", "Essential", "Everyday", "Premium", "Modern"]
FEATURES = [
    "Designed for daily use",
    "Made to last",
    "A customer favorite",
    "A thoughtful gift",
    "Great value for the price",
]

faker = Faker()
BRANDS = [faker.unique.last_name() for _ in range(40)]


class Product(Table):
    name = "product"

    def prepare(self, connection):
        limit = min(BROWSABLE, self.max_rows or BROWSABLE)
        newest = connection.execute(
            "SELECT id FROM api.product ORDER BY id DESC LIMIT %s", (limit,)
        ).fetchall()
        # Oldest first, so that adding a new id drops the oldest one.
        self.browsable_ids = deque((row[0] for row in reversed(newest)), maxlen=limit)
        # Visitors need at least one product to look at.
        if not self.browsable_ids:
            self.insert(connection)

    def insert(self, connection):
        product_id = super().insert(connection)
        self.browsable_ids.append(product_id)
        return product_id

    def new_row(self):
        category = random.choice(list(CATALOG))
        item, low, high, lightest, heaviest = random.choice(CATALOG[category])
        brand = random.choice(BRANDS)
        adjective = random.choice(ADJECTIVES)
        color = None if category == "books" else faker.color_name()
        # Cheaper products are more common than expensive ones.
        price = round(random.triangular(low, high, low + (high - low) / 4)) - 0.01
        review_count = 0 if random.random() < 0.2 else round(random.lognormvariate(3.5, 1.2))
        return {
            "sku": f"{category[:3].upper()}-"
            + "".join(random.choices(string.ascii_uppercase + string.digits, k=8)),
            # Barcodes starting with 2 are for internal use, so they match no real product.
            "barcode": faker.ean(length=13, prefixes=("2",)),
            "name": f"{brand} {adjective} {item}",
            "description": f"{adjective} {item.lower()} from {brand}. {random.choice(FEATURES)}.",
            "category": category,
            "brand": brand,
            "color": color,
            "price": round(price, 2),
            "cost": round(price * random.uniform(0.4, 0.75), 2),
            "currency": CURRENCY,
            "stock_quantity": 0 if random.random() < 0.08 else random.randint(1, 500),
            "weight_grams": random.randint(lightest, heaviest),
            "rating": round(random.triangular(1, 5, 4.4), 1) if review_count else None,
            "review_count": review_count,
            "is_active": random.random() < 0.95,
        }
