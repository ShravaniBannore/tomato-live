import os
import json
import time
import hmac
import hashlib

from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, Request, Header, HTTPException, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, Payment


router = APIRouter(
    prefix="/api/payments",
    tags=["Payments"]
)


@router.post("/webhook")
async def payment_webhook(
    request: Request,
    x_signature: str = Header(..., alias="X-Signature"),
    db: Session = Depends(get_db)
):
    secret = os.getenv(
        "PAYMENT_WEBHOOK_SECRET",
        "whsec_aiopen_r2_test"
    )

    raw_body = await request.body()

    try:
        parts = dict(
            item.split("=", 1)
            for item in x_signature.split(",")
        )
        timestamp = parts["t"]
        received_signature = parts["v1"]

        signed_payload = timestamp.encode() + b"." + raw_body

        expected_signature = hmac.new(
            secret.encode(),
            signed_payload,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(
            expected_signature,
            received_signature
        ):
            raise HTTPException(401, "Invalid webhook signature")

        event_time = int(timestamp)

        if abs(int(time.time()) - event_time) > 300:
            raise HTTPException(401, "Webhook timestamp expired")

    except HTTPException:
        raise
    except (ValueError, KeyError):
        raise HTTPException(400, "Invalid signature format")

    try:
        event = json.loads(raw_body)
        event_id = str(event["id"])
        event_type = event["type"]
        data = event["data"]
        order_id = str(data["order_id"])
        amount = Decimal(str(data["amount"]))
    except (ValueError, KeyError, TypeError, InvalidOperation):
        raise HTTPException(400, "Invalid webhook payload")

    if event_type != "payment.succeeded":
        raise HTTPException(400, "Unsupported payment event")

    if not event_id or not amount.is_finite() or amount < 0:
        raise HTTPException(400, "Invalid event ID or amount")

    try:
        # Lock the order to prevent concurrent processing.
        order = db.scalar(
            select(Order)
            .where(Order.id == order_id)
            .with_for_update()
        )

        if not order:
            raise HTTPException(404, "Order not found")

        # Check whether this event was already processed.
        existing_event = db.scalar(
            select(Payment).where(
                Payment.idempotency_key == event_id
            )
        )

        if existing_event:
            db.rollback()
            return {
                "message": "Webhook already processed",
                "order_id": order_id
            }

        if amount != Decimal(str(order.total_amount)):
            raise HTTPException(400, "Payment amount mismatch")

        payment = db.scalar(
            select(Payment)
            .where(Payment.order_id == order_id)
            .with_for_update()
        )

        if payment and payment.status == "succeeded":
            db.rollback()
            return {
                "message": "Payment already successful",
                "order_id": order_id
            }

        if payment:
            payment.status = "succeeded"
            payment.idempotency_key = event_id
            payment.provider_reference = event_id
        else:
            payment = Payment(
                order_id=order_id,
                amount=amount,
                status="succeeded",
                idempotency_key=event_id,
                provider_reference=event_id
            )
            db.add(payment)

        if order.status in ("pending", "placed"):
            order.status = "accepted"

        db.commit()

        return {
            "message": "Payment processed successfully",
            "order_id": order_id,
            "payment_status": "succeeded",
            "order_status": order.status
        }

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(500, "Payment processing failed")
