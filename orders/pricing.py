import json
from decimal import Decimal, ROUND_HALF_UP
from urllib.request import urlopen

def get_route_distance(
        pickup_latitude: float,
        pickup_longitude: float,
        destination_latitude: float,
        destination_longitude: float,
) -> Decimal:
    coordinates = (
        f"{pickup_longitude},{pickup_latitude};"
        f"{destination_longitude},{destination_latitude}"
    )

    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{coordinates}?overview=false"
    )

    with urlopen(url, timeout=15) as response:
        data = json.load(response)

    if data.get("code") != "Ok" or not data.get("routes"):
        raise ValueError("Bu manzillar orasida yo‘l topilmadi.")

    meters = Decimal(str(data["routes"][0]["distance"]))

    return (meters / Decimal("1000")).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

def calculate_price(
        starting_price: Decimal,
        price_per_km: Decimal,
        distance_km: Decimal,
) -> Decimal:
    total = starting_price + price_per_km * distance_km

    return total.quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP
    )
