"""api.user_traffic: visitors browsing the online shop, one page view per row."""

import ipaddress
import random
import uuid
from functools import cache

from faker import Faker

from .base import Table
from .product import CATALOG

SITE = "https://shop.example.com"
MAX_ACTIVE_SESSIONS = 50
USERS = 1000

# Country, country code, language, relative share of visitors. Faker needs to have
# cities for the country code and names for the language.
COUNTRIES = [
    ("Indonesia", "ID", "id-ID", 50),
    ("India", "IN", "en-IN", 10),
    ("United States", "US", "en-US", 10),
    ("Japan", "JP", "ja-JP", 8),
    ("Australia", "AU", "en-AU", 7),
    ("United Kingdom", "GB", "en-GB", 6),
    ("Germany", "DE", "de-DE", 5),
    ("Brazil", "BR", "pt-BR", 4),
]

# Device type, operating system, browsers, relative share of visitors
DEVICES = [
    ("mobile", "Android", ["Chrome", "Samsung Internet", "Firefox"], 45),
    ("mobile", "iOS", ["Safari", "Chrome"], 18),
    ("desktop", "Windows", ["Chrome", "Edge", "Firefox"], 22),
    ("desktop", "macOS", ["Safari", "Chrome", "Firefox"], 9),
    ("desktop", "Linux", ["Firefox", "Chrome"], 2),
    ("tablet", "iPadOS", ["Safari"], 4),
]

EXTERNAL_REFERRERS = [
    None,
    "https://www.google.com/",
    "https://www.bing.com/",
    "https://www.facebook.com/",
    "https://www.instagram.com/",
]

CATEGORIES = list(CATALOG)

# Where a visitor may go next from each kind of page
NEXT_PAGES = {
    "home": ["category", "category", "search", "product", "blog"],
    "category": ["product", "product", "product", "category", "home"],
    "search": ["product", "product", "search", "home"],
    "product": ["product", "category", "cart", "home"],
    "blog": ["blog", "home", "product"],
    "cart": ["checkout", "product", "home"],
    "checkout": ["home", "cart"],
}

# 198.18.0.0/15 is reserved for testing, so these never belong to a real person.
TEST_NETWORK = ipaddress.ip_network("198.18.0.0/15")


guest_faker = Faker()


def weighted(options, rng=random):
    """Pick an option, using its last item as the weight."""
    return rng.choices(options, weights=[option[-1] for option in options])[0]


def location(faker, country, country_code, language):
    latitude, longitude, city, _, _ = faker.local_latlng(country_code)
    return {
        "country": country,
        "city": city,
        "latitude": latitude,
        "longitude": longitude,
        "language": language,
    }


def guest():
    country, country_code, language, _ = weighted(COUNTRIES)
    return {
        "user_id": None,
        "full_name": None,
        "email": None,
        **location(guest_faker, country, country_code, language),
    }


@cache
def user(user_id):
    """Build a user from their id, so they are the same person in every session."""
    country, country_code, language, _ = weighted(COUNTRIES, random.Random(user_id))
    faker = Faker(language.replace("-", "_"))
    faker.seed_instance(user_id)
    return {
        "user_id": user_id,
        "full_name": faker.name(),
        "email": faker.safe_email(),
        **location(faker, country, country_code, language),
    }


def page_path(kind, product_ids):
    match kind:
        case "home":
            return "/"
        case "category":
            return f"/category/{random.choice(CATEGORIES)}"
        case "search":
            return f"/search?q={random.choice(CATEGORIES)}"
        case "product":
            return f"/product/{random.choice(product_ids)}"
        case "blog":
            return f"/blog/{random.randint(1, 30)}"
        case _:
            return f"/{kind}"


class Session:
    """One visitor. Everything except the page stays the same between views."""

    def __init__(self):
        logged_in = random.random() < 0.4
        device_type, os, browsers, _ = weighted(DEVICES)
        self.visitor = {
            "session_id": uuid.uuid4(),
            **(user(random.randint(1, USERS)) if logged_in else guest()),
            "ip_address": TEST_NETWORK[random.randrange(1, TEST_NETWORK.num_addresses - 1)],
            "device_type": device_type,
            "os": os,
            "browser": random.choice(browsers),
        }
        self.kind = random.choice(["home", "home", "category", "product", "blog"])
        self.referrer = random.choice(EXTERNAL_REFERRERS)
        self.views_left = random.randint(1, 15)

    def view_page(self, product_ids):
        page_url = SITE + page_path(self.kind, product_ids)
        view = {
            **self.visitor,
            "page_url": page_url,
            "referrer": self.referrer,
            "status_code": random.choices([200, 404, 500], weights=[96, 3, 1])[0],
            "response_time_ms": round(random.lognormvariate(4.8, 0.6)),
        }
        self.referrer = page_url
        self.kind = random.choice(NEXT_PAGES[self.kind])
        self.views_left -= 1
        return view


class UserTraffic(Table):
    name = "user_traffic"
    trim_every = 500

    def __init__(self, rows_per_minute, max_rows, product):
        super().__init__(rows_per_minute, max_rows)
        self.product = product
        self.sessions = []

    def new_row(self):
        start_new = len(self.sessions) < MAX_ACTIVE_SESSIONS and random.random() < 0.15
        if start_new or not self.sessions:
            self.sessions.append(Session())
            session = self.sessions[-1]
        else:
            session = random.choice(self.sessions)
        view = session.view_page(self.product.browsable_ids)
        if session.views_left == 0:
            self.sessions.remove(session)
        return view
