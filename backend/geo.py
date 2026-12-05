"""Distances between donor cities and centers."""

from math import asin, cos, radians, sin, sqrt

# Latitude / longitude of every city used in the synthetic data
# (same values as data/generate_data.py).
CITY_COORDS = {
    "Mumbai": (19.08, 72.88), "Delhi": (28.61, 77.21), "Bengaluru": (12.97, 77.59),
    "Chennai": (13.08, 80.27), "Hyderabad": (17.39, 78.49), "Kolkata": (22.57, 88.36),
    "Pune": (18.52, 73.86), "Ahmedabad": (23.02, 72.57), "Jaipur": (26.91, 75.79),
    "Lucknow": (26.85, 80.95), "Kochi": (9.93, 76.27), "Chandigarh": (30.73, 76.78),
    "Bhopal": (23.26, 77.41), "Coimbatore": (11.02, 76.96), "Vellore": (12.92, 79.13),
    "Patna": (25.59, 85.14), "Bhubaneswar": (20.30, 85.82), "Guwahati": (26.14, 91.74),
    "Indore": (22.72, 75.86), "Nagpur": (21.15, 79.09), "Raipur": (21.25, 81.63),
    "Ranchi": (23.34, 85.31), "Dehradun": (30.32, 78.03), "Varanasi": (25.32, 82.97),
    "Madurai": (9.93, 78.12), "Mysuru": (12.30, 76.64), "Siliguri": (26.73, 88.40),
    "Jodhpur": (26.24, 73.02),
}


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Straight-line distance over the Earth's surface (not road distance)."""
    p1, p2 = radians(lat1), radians(lat2)
    a = (sin((p2 - p1) / 2) ** 2
         + cos(p1) * cos(p2) * sin(radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * asin(sqrt(a))


def nearest_center(city: str, centers: list, center_type: str):
    """
    Closest center of one type to a city.

    `centers` is a list of dicts from centers.csv. Returns (center, km).
    """
    lat, lon = CITY_COORDS[city]
    options = [
        (haversine_km(lat, lon, c["latitude"], c["longitude"]), c["center_id"], c)
        for c in centers if c["type"] == center_type
    ]
    km, _, center = min(options)
    return center, round(km, 1)
