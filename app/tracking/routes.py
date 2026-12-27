
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models import Order, User
from app.auth.dependencies import require_role as require_roles
from app.tracking.service import tracking_stream


router = APIRouter(
    prefix="/api/orders",
    tags=["Live Tracking"]
)


@router.get("/{order_id}/track")
def track_order(
    order_id: str,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.customer_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return StreamingResponse(
        tracking_stream(SessionLocal, order_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
