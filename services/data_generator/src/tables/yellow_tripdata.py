"""api.yellow_tripdata: taxi trips in the format of the NYC TLC yellow taxi records.

Fields: https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf
Fares: https://www.nyc.gov/site/tlc/passengers/taxi-fare.page
"""

import math
import random
from datetime import datetime, timedelta
from typing import NamedTuple
from zoneinfo import ZoneInfo

from .base import Table

NEW_YORK = ZoneInfo("America/New_York")


class Zone(NamedTuple):
    id: int  # TLC Taxi Zone
    latitude: float  # Approximate center, used to estimate distances
    longitude: float
    weight: int  # Relative share of trips
    area: str


# Manhattan is "cbd" up to 60th Street, "midtown_north" up to 96th, then "uptown".
ZONES = [
    Zone(237, 40.768, -73.965, 50, "midtown_north"),  # Upper East Side South
    Zone(236, 40.780, -73.957, 45, "midtown_north"),  # Upper East Side North
    Zone(141, 40.767, -73.959, 22, "midtown_north"),  # Lenox Hill West
    Zone(142, 40.771, -73.983, 28, "midtown_north"),  # Lincoln Square East
    Zone(239, 40.783, -73.978, 25, "midtown_north"),  # Upper West Side South
    Zone(238, 40.791, -73.973, 18, "midtown_north"),  # Upper West Side North
    Zone(161, 40.758, -73.978, 45, "cbd"),  # Midtown Center
    Zone(162, 40.756, -73.972, 33, "cbd"),  # Midtown East
    Zone(230, 40.760, -73.985, 32, "cbd"),  # Times Sq/Theatre District
    Zone(186, 40.748, -73.992, 32, "cbd"),  # Penn Station/Madison Sq West
    Zone(170, 40.747, -73.978, 28, "cbd"),  # Murray Hill
    Zone(234, 40.740, -73.990, 28, "cbd"),  # Union Sq
    Zone(48, 40.762, -73.990, 25, "cbd"),  # Clinton East
    Zone(68, 40.748, -73.999, 23, "cbd"),  # East Chelsea
    Zone(79, 40.727, -73.985, 22, "cbd"),  # East Village
    Zone(249, 40.734, -74.004, 19, "cbd"),  # West Village
    Zone(148, 40.718, -73.990, 10, "cbd"),  # Lower East Side
    Zone(231, 40.717, -74.008, 11, "cbd"),  # TriBeCa/Civic Center
    Zone(87, 40.706, -74.007, 7, "cbd"),  # Financial District North
    Zone(74, 40.801, -73.938, 6, "uptown"),  # East Harlem North
    Zone(166, 40.810, -73.962, 5, "uptown"),  # Morningside Heights
    Zone(244, 40.841, -73.941, 2, "uptown"),  # Washington Heights South
    Zone(7, 40.762, -73.921, 3, "city"),  # Astoria
    Zone(226, 40.738, -73.927, 2, "city"),  # Sunnyside
    Zone(181, 40.671, -73.982, 2, "city"),  # Park Slope
    Zone(255, 40.719, -73.957, 2, "city"),  # Williamsburg (North Side)
    Zone(33, 40.695, -73.995, 2, "city"),  # Brooklyn Heights
    Zone(132, 40.645, -73.785, 20, "jfk"),  # JFK Airport
    Zone(138, 40.774, -73.873, 18, "laguardia"),  # LaGuardia Airport
]
# Taxis bring people here, but rarely pick them up.
DROPOFF_ONLY_ZONES = [
    Zone(1, 40.690, -74.177, 2, "newark"),  # Newark Airport
    Zone(265, 40.950, -73.830, 2, "outside_city"),  # Outside of NYC
]
MANHATTAN = {"cbd", "midtown_north", "uptown"}

VENDORS = {1: 20, 2: 74, 6: 1, 7: 5}
PASSENGERS = {1: 76, 2: 14, 3: 4, 4: 3, 5: 2, 6: 1}
PAYMENT_TYPES = {0: 15, 1: 70, 2: 12, 3: 0.5, 4: 2, 5: 0.3, 6: 0.2}
REQUEST_SOURCES = {"HV0003": 60, "HV0005": 20, "A": 17, "CC": 3}

# Approximate tolls in dollars
TUNNEL_TOLL = 6.94
NEWARK_TOLL = 20.00


def pick(weights):
    return random.choices(list(weights), weights=weights.values())[0]


def pick_zone(zones):
    return random.choices(zones, weights=[zone.weight for zone in zones])[0]


def street_miles(pickup, dropoff):
    """Estimate the driving distance from the zone centers."""
    if pickup.id == dropoff.id:
        return random.uniform(0.3, 1.2)
    north = (dropoff.latitude - pickup.latitude) * 69.0
    east = (dropoff.longitude - pickup.longitude) * 52.3
    return max(0.3, math.hypot(north, east) * random.uniform(1.15, 1.45))


def miles_per_hour(miles, hour):
    speed = 9 if 7 <= hour < 20 else 13
    if miles > 6:
        speed += 9  # Long trips use highways.
    return speed * random.uniform(0.75, 1.3)


def metered_fare(miles, minutes):
    """$3.00, plus $0.70 per fifth of a mile, or per minute when slow or stopped."""
    slow_minutes = minutes * random.uniform(0.15, 0.4)
    units = math.ceil(miles * 0.9 * 5) + int(slow_minutes)
    return 3.00 + 0.70 * units


class YellowTripdata(Table):
    name = "yellow_tripdata"
    trim_every = 500

    def new_row(self):
        pickup = pick_zone(ZONES)
        dropoff = pick_zone(ZONES + DROPOFF_ONLY_ZONES)
        while dropoff == pickup and pickup.area in ("jfk", "laguardia"):
            dropoff = pick_zone(ZONES)
        areas = {pickup.area, dropoff.area}

        # The trip has just ended.
        ended_at = datetime.now(NEW_YORK).replace(microsecond=0)
        miles = street_miles(pickup, dropoff)
        minutes = miles / miles_per_hour(miles, ended_at.hour) * 60 + random.uniform(1, 4)
        started_at = ended_at - timedelta(seconds=round(minutes * 60))
        rush_hour = started_at.weekday() < 5 and 16 <= started_at.hour < 20
        overnight = started_at.hour >= 20 or started_at.hour < 6

        payment_type = pick(PAYMENT_TYPES)
        # Flex Fare trips are booked in an app, with a price agreed in advance.
        flex_fare = payment_type == 0

        rate_code = 1
        extra = 2.50 * rush_hour + 1.00 * overnight
        fare = metered_fare(miles, minutes)
        if "newark" in areas:
            rate_code = 3
            fare += 20.00
        elif "outside_city" in areas:
            # The meter runs at double the rate beyond the city limits.
            rate_code = 4
            fare *= random.uniform(1.2, 1.6)
        elif "jfk" in areas and areas & MANHATTAN:
            rate_code = 2
            fare = 70.00
            extra = 5.00 * rush_hour
        elif random.random() < 0.01:
            rate_code = 5
            fare = float(random.randrange(20, 151, 5))
        elif random.random() < 0.01:
            rate_code = 99
        if "laguardia" in areas:
            extra += 5.00
        if flex_fare:
            fare *= random.uniform(0.85, 1.25)
            extra = 0.0

        tolls = 0.0
        if "newark" in areas:
            tolls = NEWARK_TOLL
        elif areas & {"jfk", "laguardia"} and random.random() < 0.45:
            tolls = TUNNEL_TOLL

        charges = {
            "fare_amount": round(fare, 2),
            "extra": extra,
            "mta_tax": 0.00 if "newark" in areas else 0.50,
            "tolls_amount": tolls,
            "improvement_surcharge": 1.00,
            "congestion_surcharge": 2.50 if areas & {"cbd", "midtown_north"} else 0.00,
            "airport_fee": 2.00 if pickup.area in ("jfk", "laguardia") else 0.00,
            "cbd_congestion_fee": 0.75 if "cbd" in areas else 0.00,
        }
        if flex_fare:
            # As in the published records, these are missing for Flex Fare trips.
            charges["congestion_surcharge"] = charges["airport_fee"] = None
        subtotal = sum(amount for amount in charges.values() if amount)
        tips = payment_type == 1 and random.random() < 0.93
        tip = round(subtotal * random.choice([0.10, 0.15, 0.20, 0.20, 0.25]), 2) if tips else 0.00

        return {
            "vendorid": pick(VENDORS),
            "tpep_pickup_datetime": started_at.replace(tzinfo=None),
            "tpep_dropoff_datetime": ended_at.replace(tzinfo=None),
            "passenger_count": None if flex_fare else pick(PASSENGERS),
            "trip_distance": round(miles, 2),
            "ratecodeid": None if flex_fare else rate_code,
            "store_and_fwd_flag": None if flex_fare else random.choices("NY", [99, 1])[0],
            "pulocationid": pickup.id,
            "dolocationid": dropoff.id,
            "payment_type": payment_type,
            **charges,
            "tip_amount": tip,
            "total_amount": round(subtotal + tip, 2),
            "request_source": pick(REQUEST_SOURCES) if flex_fare else None,
        }
