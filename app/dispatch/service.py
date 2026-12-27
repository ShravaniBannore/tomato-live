
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, Restaurant, Rider, DispatchOffer
from app.dispatch.matching import calculate_distance


OFFER_TIMEOUT_SECONDS = 30


def create_dispatch_offer(db: Session, order_id: str):
    """
    Find the nearest eligible rider and create a dispatch offer.
    """

    # Lock the order to prevent concurrent dispatch.
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id)
        .with_for_update()
    )

    if not order:
        raise ValueError("Order not found")

    if order.status not in ("pending", "dispatching"):
        raise ValueError("Order is not available for dispatch")

    if order.rider_id is not None:
        raise ValueError("Order already assigned")

    now = datetime.now(timezone.utc)

    # Prevent duplicate active offers.
    active_offer = db.scalar(
        select(DispatchOffer)
        .where(
            DispatchOffer.order_id == order.id,
            DispatchOffer.status == "pending",
            DispatchOffer.expires_at > now
        )
        .with_for_update()
    )

    if active_offer:
        return None

    # Get restaurant location.
    restaurant = db.get(Restaurant, order.restaurant_id)

    if not restaurant:
        raise ValueError("Restaurant not found")

    if (
        restaurant.latitude is None
        or restaurant.longitude is None
    ):
        raise ValueError("Restaurant GPS coordinates are missing")

    # Lock eligible riders.
    riders = db.scalars(
        select(Rider)
        .where(
            Rider.status == "online",
            Rider.latitude.isnot(None),
            Rider.longitude.isnot(None),
            Rider.active_orders < Rider.capacity
        )
        .order_by(Rider.id)
        .with_for_update(skip_locked=True)
    ).all()

    if not riders:
        return None

    # Exclude riders already contacted for this order.
    existing_offers = db.scalars(
        select(DispatchOffer.rider_id)
        .where(DispatchOffer.order_id == order.id)
    ).all()

    already_contacted = set(existing_offers)

    available_riders = [
        rider for rider in riders
        if rider.id not in already_contacted
    ]

    if not available_riders:
        return None

    # Find nearest rider.
    nearest = None
    shortest_distance = float("inf")

    for rider in available_riders:

        distance = calculate_distance(
            restaurant.latitude,
            restaurant.longitude,
            rider.latitude,
            rider.longitude
        )

        if distance < shortest_distance:
            shortest_distance = distance
            nearest = rider

    if nearest is None:
        return None

    # Create dispatch offer.
    now = datetime.now(timezone.utc)

    offer = DispatchOffer(
        order_id=order.id,
        rider_id=nearest.id,
        status="pending",
        expires_at=now + timedelta(
            seconds=OFFER_TIMEOUT_SECONDS
        )
    )

    db.add(offer)

    order.status = "dispatching"

    try:
        db.commit()
        db.refresh(offer)

    except Exception:
        db.rollback()
        raise

    return {
        "offer_id": offer.id,
        "order_id": order.id,
        "rider_id": nearest.id,
        "distance_km": round(shortest_distance, 2),
        "expires_at": offer.expires_at
    }
