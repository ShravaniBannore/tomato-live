
import time
from datetime import datetime, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Order, DispatchOffer
from app.dispatch.service import create_dispatch_offer


POLL_INTERVAL_SECONDS = 2
BATCH_SIZE = 50


def expire_old_offers(db):
    """Expire offers whose response time has passed."""

    now = datetime.now(timezone.utc)

    expired_offers = db.scalars(
        select(DispatchOffer).where(
            DispatchOffer.status == "pending",
            DispatchOffer.expires_at <= now
        )
    ).all()

    for offer in expired_offers:
        offer.status = "expired"

        order = db.get(Order, offer.order_id)

        if order and order.rider_id is None:
            order.status = "pending"

    db.commit()


def process_pending_orders(db):
    """Find pending orders and create rider offers."""

    orders = db.scalars(
        select(Order)
        .where(
            Order.status == "pending",
            Order.rider_id.is_(None)
        )
        .order_by(Order.created_at.asc())
        .limit(BATCH_SIZE)
    ).all()

    for order in orders:
        try:
            result = create_dispatch_offer(db, order.id)

            if result:
                print(
                    f"Offer created: Order={result['order_id']} "
                    f"Rider={result['rider_id']}",
                    flush=True
                )

        except Exception as error:
            db.rollback()
            print(
                f"Dispatch error for order {order.id}: {error}",
                flush=True
            )


def run_worker():
    """Continuously process dispatch jobs."""

    print("Tomato Live Dispatch Worker Started!", flush=True)

    while True:
        db = SessionLocal()

        try:
            expire_old_offers(db)
            process_pending_orders(db)

        except Exception as error:
            db.rollback()
            print(f"Worker error: {error}", flush=True)

        finally:
            db.close()

        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        run_worker()
    except KeyboardInterrupt:
        print("Dispatch Worker Stopped!", flush=True)
