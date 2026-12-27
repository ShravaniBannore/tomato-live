
import asyncio
import json
from math import radians, sin, cos, sqrt, atan2

from sqlalchemy import select

from app.models import Order, Rider


def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two GPS coordinates in KM."""

    earth_radius = 6371

    lat1, lon1, lat2, lon2 = map(
        radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    return earth_radius * 2 * atan2(
        sqrt(a), sqrt(1 - a)
    )


def get_order_tracking(db, order_id: str):
    order = db.scalar(
        select(Order).where(Order.id == order_id)
    )

    if not order:
        return None

    rider = None
    restaurant = order.restaurant

    if order.rider_id:
        rider = db.scalar(
            select(Rider).where(Rider.id == order.rider_id)
        )

    eta_minutes = None
    distance_km = None

    if (
        rider
        and rider.latitude is not None
        and rider.longitude is not None
        and restaurant.latitude is not None
        and restaurant.longitude is not None
    ):
        distance_km = calculate_distance(
            rider.latitude,
            rider.longitude,
            restaurant.latitude,
            restaurant.longitude
        )

        # Approximate ETA using assumed average speed of 25 km/h.
        eta_minutes = round(
            (distance_km / 25) * 60
        )

    return {
        "order_id": order.id,
        "status": order.status,
        "rider_id": rider.id if rider else None,
        "latitude": rider.latitude if rider else None,
        "longitude": rider.longitude if rider else None,
        "distance_km": round(distance_km, 2)
        if distance_km is not None else None,
        "eta_minutes": eta_minutes,
        "last_location_update": (
            rider.last_location_update.isoformat()
            if rider and rider.last_location_update
            else None
        )
    }


async def tracking_stream(db_factory, order_id: str):
    previous_data = None

    while True:
        db = db_factory()

        try:
            data = get_order_tracking(db, order_id)
        finally:
            db.close()

        if data is None:
            yield {
                "event": "error",
                "data": json.dumps({
                    "message": "Order not found"
                })
            }
            break

        if data != previous_data:
            yield {
                "event": "location_update",
                "data": json.dumps(data)
            }

            previous_data = data

        if data["status"] in ("delivered", "cancelled"):
            break

        await asyncio.sleep(5)
