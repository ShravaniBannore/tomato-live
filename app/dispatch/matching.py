
import math

from sqlalchemy.orm import Session

from app.models import Rider


def calculate_distance(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float
) -> float:
    """
    Calculate distance between two GPS coordinates
    using the Haversine formula.
    Returns distance in kilometers.
    """

    earth_radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return earth_radius * c


def find_nearest_rider(
    db: Session,
    restaurant_latitude: float,
    restaurant_longitude: float
):
    """
    Find nearest available rider with free capacity.
    """

    riders = db.query(Rider).filter(
        Rider.status == "online",
        Rider.latitude.isnot(None),
        Rider.longitude.isnot(None),
        Rider.active_orders < Rider.capacity
    ).all()

    nearest_rider = None
    shortest_distance = float("inf")

    for rider in riders:

        distance = calculate_distance(
            restaurant_latitude,
            restaurant_longitude,
            rider.latitude,
            rider.longitude
        )

        if distance < shortest_distance:
            shortest_distance = distance
            nearest_rider = rider

    if nearest_rider is None:
        return None

    return {
        "rider_id": nearest_rider.id,
        "distance_km": round(shortest_distance, 2)
    }


def get_nearest_rider(
    db: Session,
    restaurant_latitude: float,
    restaurant_longitude: float
):
    return find_nearest_rider(
        db=db,
        restaurant_latitude=restaurant_latitude,
        restaurant_longitude=restaurant_longitude
    )
