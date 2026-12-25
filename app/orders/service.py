from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Order, Restaurant
from app.orders.schemas import OrderCreate


def create_order(
    data: OrderCreate,
    customer_id: str,
    idempotency_key: str,
    db: Session
):
    existing_order = db.scalar(
        select(Order).where(
            Order.customer_id == customer_id,
            Order.idempotency_key == idempotency_key
        )
    )

    if existing_order:
        return existing_order

    restaurant = db.scalar(
        select(Restaurant).where(
            Restaurant.id == data.restaurant_id,
            Restaurant.is_active.is_(True)
        )
    )

    if not restaurant:
        raise ValueError("Restaurant not found or inactive")

    order = Order(
        customer_id=customer_id,
        restaurant_id=data.restaurant_id,
        total_amount=data.total_amount,
        delivery_address=data.delivery_address,
        status="pending",
        idempotency_key=idempotency_key
    )

    db.add(order)

    try:
        db.commit()
        db.refresh(order)
        return order

    except IntegrityError:
        db.rollback()

        existing_order = db.scalar(
            select(Order).where(
                Order.customer_id == customer_id,
                Order.idempotency_key == idempotency_key
            )
        )

        if existing_order:
            return existing_order

        raise ValueError("Database conflict while creating order")
