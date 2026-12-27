
import time
import logging

from datetime import datetime, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Order, DispatchOffer
from app.dispatch.service import create_dispatch_offer


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

POLL_INTERVAL = 2
BATCH_SIZE = 50


def process_expired_offers():
    db = SessionLocal()

    try:
        now = datetime.now(timezone.utc)

        offers = db.scalars(
            select(DispatchOffer)
            .where(
                DispatchOffer.status == "pending",
                DispatchOffer.expires_at <= now
            )
            .with_for_update(skip_locked=True)
        ).all()

        expired_count = 0

        for offer in offers:
            offer.status = "expired"
            expired_count += 1

        db.commit()

        if expired_count:
            logger.info(
                "%s offers expired",
                expired_count
            )

        return expired_count

    except Exception:
        db.rollback()
        logger.exception("Error processing expired offers")
        raise

    finally:
        db.close()


def process_orders_for_reassignment():
    db = SessionLocal()

    try:
        order_ids = db.scalars(
            select(Order.id)
            .where(
                Order.status == "dispatching",
                Order.rider_id.is_(None)
            )
            .limit(BATCH_SIZE)
        ).all()

    finally:
        db.close()

    processed = 0

    for order_id in order_ids:
        db = SessionLocal()

        try:
            result = create_dispatch_offer(db, order_id)

            if result:
                logger.info(
                    "New rider offer created: %s",
                    result
                )
                processed += 1

        except ValueError as error:
            logger.warning(
                "Order %s: %s",
                order_id,
                error
            )

        except Exception:
            db.rollback()
            logger.exception(
                "Reassignment failed for order %s",
                order_id
            )

        finally:
            db.close()

    return processed


def process_pending_orders():
    db = SessionLocal()

    try:
        order_ids = db.scalars(
            select(Order.id)
            .where(
                Order.status == "pending",
                Order.rider_id.is_(None)
            )
            .limit(BATCH_SIZE)
        ).all()

    finally:
        db.close()

    for order_id in order_ids:
        db = SessionLocal()

        try:
            result = create_dispatch_offer(db, order_id)

            if result:
                logger.info(
                    "Dispatch offer created: %s",
                    result
                )

        except ValueError as error:
            logger.warning(
                "Skipping order %s: %s",
                order_id,
                error
            )

        except Exception:
            db.rollback()
            logger.exception(
                "Dispatch failed for order %s",
                order_id
            )

        finally:
            db.close()


def run_worker():
    logger.info("Dispatch worker started")

    while True:
        try:
            process_expired_offers()
            process_pending_orders()
            process_orders_for_reassignment()

        except Exception:
            logger.exception("Worker cycle failed")

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run_worker()
