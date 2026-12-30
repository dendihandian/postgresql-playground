"""The tables to fill. Each one has its own module in this package."""

import os

from .product import Product
from .user_traffic import UserTraffic
from .yellow_tripdata import YellowTripdata

TABLE_NAMES = [Product.name, UserTraffic.name, YellowTripdata.name]


def setting(name, default):
    return float(os.environ.get(name) or default)


def create_tables():
    product = Product(
        rows_per_minute=setting("PRODUCTS_PER_MINUTE", 6),
        max_rows=int(setting("MAX_PRODUCTS", 10_000)),
    )
    user_traffic = UserTraffic(
        rows_per_minute=setting("ROWS_PER_SECOND", 1) * 60,
        max_rows=int(setting("MAX_ROWS", 100_000)),
        product=product,
    )
    yellow_tripdata = YellowTripdata(
        rows_per_minute=setting("YELLOW_TRIPS_PER_MINUTE", 30),
        max_rows=int(setting("MAX_YELLOW_TRIPS", 100_000)),
    )
    # Tables are prepared in this order, so list a table after the ones it uses.
    return [product, user_traffic, yellow_tripdata]
