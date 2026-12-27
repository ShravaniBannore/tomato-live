
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DispatchOffer, Order, Rider, User
from app.auth.dependencies import require_role


router = APIRouter(
    prefix="/api/dispatch",
    tags=["Dispatch"]
)


# --------------------------------------------------
# 1. GET PENDING OFFERS FOR LOGGED-IN RIDER
# --------------------------------------------------

@router.get("/offers/my")
def get_my_offers(
    current_user: User = Depends(require_role("rider")),
    db: Session = Depends(get_db)
):
    rider = db.scalar(
        select(Rider).where(
            Rider.user_id == current_user.id
        )
    )

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider profile not found"
        )

    now = datetime.now(timezone.utc)

    offers = db.scalars(
        select(DispatchOffer)
        .where(
            DispatchOffer.rider_id == rider.id,
            DispatchOffer.status == "pending",
            DispatchOffer.expires_at > now
        )
        .order_by(DispatchOffer.created_at.desc())
    ).all()

    return {
        "rider_id": rider.id,
        "total_offers": len(offers),
        "offers": [
            {
                "offer_id": offer.id,
                "order_id": offer.order_id,
                "status": offer.status,
                "expires_at": offer.expires_at,
                "created_at": offer.created_at
            }
            for offer in offers
        ]
    }


# --------------------------------------------------
# 2. ACCEPT OR REJECT OFFER SERVICE
# --------------------------------------------------

def respond_to_offer(
    offer_id: str,
    decision: str,
    current_user: User,
    db: Session
):

    if decision not in ("accepted", "rejected"):
        raise HTTPException(
            status_code=400,
            detail="Decision must be accepted or rejected"
        )

    try:
        # Lock rider
        rider = db.scalar(
            select(Rider)
            .where(Rider.user_id == current_user.id)
            .with_for_update()
        )

        if not rider:
            raise HTTPException(
                status_code=404,
                detail="Rider profile not found"
            )

        # Lock offer
        offer = db.scalar(
            select(DispatchOffer)
            .where(DispatchOffer.id == offer_id)
            .with_for_update()
        )

        if not offer or offer.rider_id != rider.id:
            raise HTTPException(
                status_code=404,
                detail="Offer not found"
            )

        if offer.status != "pending":
            raise HTTPException(
                status_code=409,
                detail="Offer is no longer pending"
            )

        now = datetime.now(timezone.utc)

        # Check expiration
        if offer.expires_at <= now:
            offer.status = "expired"
            db.commit()

            raise HTTPException(
                status_code=410,
                detail="Offer has expired"
            )

        # Lock order
        order = db.scalar(
            select(Order)
            .where(Order.id == offer.order_id)
            .with_for_update()
        )

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        # Reject offer
        if decision == "rejected":

            offer.status = "rejected"
            offer.responded_at = now

            db.commit()

            return {
                "message": "Offer rejected successfully",
                "offer_id": offer.id
            }

        # Validate assignment
        if order.rider_id is not None:
            raise HTTPException(
                status_code=409,
                detail="Order already assigned"
            )

        if order.status != "dispatching":
            raise HTTPException(
                status_code=409,
                detail="Order is not available for assignment"
            )

        if rider.status != "online":
            raise HTTPException(
                status_code=409,
                detail="Rider is not online"
            )

        if rider.active_orders >= rider.capacity:
            raise HTTPException(
                status_code=409,
                detail="Rider capacity is full"
            )

        # Assign rider
        order.rider_id = rider.id
        order.status = "assigned"

        rider.active_orders += 1

        offer.status = "accepted"
        offer.responded_at = now

        db.commit()

        return {
            "message": "Offer accepted successfully",
            "offer_id": offer.id,
            "order_id": order.id,
            "rider_id": rider.id,
            "order_status": order.status,
            "rider_active_orders": rider.active_orders
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# 3. ACCEPT OFFER API
# --------------------------------------------------

@router.post("/offers/{offer_id}/accept")
def accept_offer(
    offer_id: str,
    current_user: User = Depends(require_role("rider")),
    db: Session = Depends(get_db)
):
    return respond_to_offer(
        offer_id=offer_id,
        decision="accepted",
        current_user=current_user,
        db=db
    )


# --------------------------------------------------
# 4. REJECT OFFER API
# --------------------------------------------------

@router.post("/offers/{offer_id}/reject")
def reject_offer(
    offer_id: str,
    current_user: User = Depends(require_role("rider")),
    db: Session = Depends(get_db)
):
    return respond_to_offer(
        offer_id=offer_id,
        decision="rejected",
        current_user=current_user,
        db=db
    )
