"""
Generate synthetic tourism data with realistic quality issues.

Hotels: 50 properties across 5 Moroccan regions, with 3 deliberate duplicate records
and some capacity/rating issues.

Visits: ~2000 records spanning 2022-2024, with:
  - Mixed date formats
  - Mixed currencies (MAD, USD, EUR)
  - Some checkout <= checkin (to be dropped in silver)
  - Some orphaned hotel_ids (to be dropped in silver)
  - Inconsistent region codes across source files
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

OUT = Path(__file__).parent

# ── Regions ────────────────────────────────────────────────────────────────────
# Source files use inconsistent codes — silver layer normalises them
REGIONS = {
    "MAR-NORTH": {"cities": ["Tangier", "Tetouan", "Chefchaouen", "Al Hoceima"]},
    "MAR-SOUTH": {"cities": ["Agadir", "Tiznit", "Taroudant", "Dakhla"]},
    "MAR-CENTRE": {"cities": ["Marrakech", "Beni Mellal", "Khouribga", "El Jadida"]},
    "MAR-EAST":  {"cities": ["Fes", "Meknes", "Ifrane", "Taza"]},
    "MAR-WEST":  {"cities": ["Casablanca", "Rabat", "Sale", "Kenitra"]},
}

# Messy region aliases that will appear in the raw data
REGION_ALIASES = {
    "MAR-NORTH":  ["mar-n", "MAR_N", "North", "NORTH", "MAR-NORTH"],
    "MAR-SOUTH":  ["mar-s", "MAR_S", "South", "SOUTH", "MAR-SOUTH"],
    "MAR-CENTRE": ["mar-c", "MAR_C", "Centre", "CENTER", "MAR-CENTRE"],
    "MAR-EAST":   ["mar-e", "MAR_E", "East", "EAST", "MAR-EAST"],
    "MAR-WEST":   ["mar-w", "MAR_W", "West", "WEST", "MAR-WEST"],
}

HOTEL_PREFIXES = ["Hotel", "Riad", "Resort", "Palace", "Dar", "Villa", "Kasbah"]
HOTEL_SUFFIXES = [
    "Atlas", "Oasis", "Medina", "Royal", "Sahara", "Andalus", "Marjane",
    "Bab", "Zitoun", "Firdaous", "Nassim", "Bahriya", "Souss", "Taghazout",
    "Berbere", "Tizi", "Argan", "Jnan", "Fassia", "Anfa",
]
NATIONALITIES = [
    "FR", "GB", "DE", "ES", "IT", "US", "NL", "BE", "MA", "DZ",
    "TN", "SA", "AE", "JP", "CN", "BR", "CA", "PT", "PL", "RU",
]
CURRENCIES = ["MAD", "EUR", "USD"]


def _random_date(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))


# ── Generate hotels ────────────────────────────────────────────────────────────
hotels = []
used_names: set[str] = set()

for region_code, meta in REGIONS.items():
    for i, city in enumerate(meta["cities"]):
        for j in range(2 if i < 2 else 1):  # 2-3 hotels per city
            suffix = random.choice(HOTEL_SUFFIXES)
            prefix = random.choice(HOTEL_PREFIXES)
            name = f"{prefix} {suffix} {city}"
            # avoid exact name collision
            while name in used_names:
                suffix = random.choice(HOTEL_SUFFIXES)
                name = f"{prefix} {suffix} {city}"
            used_names.add(name)

            region_alias = random.choice(REGION_ALIASES[region_code])
            capacity = random.choice([30, 45, 60, 80, 120, 160, 200, 240, 300])
            star_rating = random.randint(2, 5)

            hotels.append({
                "hotel_id": f"HTL-{len(hotels)+1:03d}",
                "name": name,
                "region_code": region_alias,
                "city": city,
                "star_rating": star_rating,
                "capacity": capacity,
            })

# Inject 3 duplicate records (same hotel_id, slightly different name — data entry drift)
for dup_src in random.sample(hotels[:15], 3):
    dup = dict(dup_src)
    dup["name"] = dup["name"].lower()  # different casing
    dup["star_rating"] = dup["star_rating"] + random.choice([-1, 0, 1])
    hotels.append(dup)

# Inject 2 hotels with missing capacity (will be dropped in silver)
for _ in range(2):
    hotels.append({
        "hotel_id": f"HTL-BAD-{_+1}",
        "name": "Unnamed Property",
        "region_code": "MAR-CENTRE",
        "city": "Marrakech",
        "star_rating": 3,
        "capacity": "",  # missing
    })

valid_hotel_ids = {h["hotel_id"] for h in hotels if not h["hotel_id"].startswith("HTL-BAD")}

# ── Write hotels_raw.csv ───────────────────────────────────────────────────────
with open(OUT / "hotels_raw.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["hotel_id", "name", "region_code", "city", "star_rating", "capacity"])
    writer.writeheader()
    writer.writerows(hotels)

print(f"hotels_raw.csv: {len(hotels)} rows ({len(valid_hotel_ids)} valid hotel_ids, 3 dups, 2 missing capacity)")


# ── Generate visits ────────────────────────────────────────────────────────────
START = date(2022, 1, 1)
END   = date(2024, 12, 31)

visits = []
valid_hotel_list = [h for h in hotels if h["hotel_id"] in valid_hotel_ids]

for i in range(2000):
    hotel = random.choice(valid_hotel_list)
    checkin = _random_date(START, date(2024, 12, 20))
    nights  = random.randint(1, 14)
    checkout = checkin + timedelta(days=nights)
    num_guests = random.randint(1, 4)
    currency = random.choice(CURRENCIES)
    base_rate = random.uniform(300, 3000) if currency == "MAD" else random.uniform(30, 300)
    revenue = round(base_rate * nights * (0.8 + random.random() * 0.4), 2)
    nationality = random.choice(NATIONALITIES)

    # Mix date formats to add realistic noise
    if i % 7 == 0:
        checkin_str  = checkin.strftime("%d/%m/%Y")
        checkout_str = checkout.strftime("%d/%m/%Y")
    else:
        checkin_str  = checkin.isoformat()
        checkout_str = checkout.isoformat()

    visits.append({
        "record_id": f"VIS-{i+1:05d}",
        "hotel_id": hotel["hotel_id"],
        "checkin_date": checkin_str,
        "checkout_date": checkout_str,
        "num_guests": num_guests,
        "nationality": nationality,
        "revenue_local": revenue,
        "currency": currency,
    })

# Inject bad rows
# checkout <= checkin
for k in range(10):
    bad = dict(visits[k])
    bad["record_id"] = f"VIS-BAD-{k+1:02d}"
    bad["checkout_date"] = bad["checkin_date"]
    visits.append(bad)

# Unknown hotel_id
for k in range(5):
    bad = dict(visits[k])
    bad["record_id"] = f"VIS-ORPHAN-{k+1:02d}"
    bad["hotel_id"] = "HTL-UNKNOWN"
    visits.append(bad)

random.shuffle(visits)

with open(OUT / "visits_raw.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["record_id", "hotel_id", "checkin_date", "checkout_date", "num_guests", "nationality", "revenue_local", "currency"])
    writer.writeheader()
    writer.writerows(visits)

print(f"visits_raw.csv: {len(visits)} rows (10 bad-date, 5 orphan hotel_id)")
