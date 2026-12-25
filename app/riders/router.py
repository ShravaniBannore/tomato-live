
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Rider, User


router = APIRouter(
    prefix="/api/riders",
    tags=["Riders"]
)


# GPS Location Schema
class RiderLocationUpdate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


# 1. Register Rider
@router.post("/register")
def register_rider(
    user_id: str,
    vehicle_type: str,
    capacity: int = 1,
    db: Session = Depends(get_db)
):
    if capacity < 1:
        raise HTTPException(
            status_code=400,
            detail="Capacity must be at least 1"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    existing_rider = db.query(Rider).filter(
        Rider.user_id == user_id
    ).first()

    if existing_rider:
        raise HTTPException(
            status_code=400,
            detail="Rider already registered"
        )

    rider = Rider(
        user_id=user_id,
        vehicle_type=vehicle_type,
        capacity=capacity,
        status="offline",
        active_orders=0
    )

    db.add(rider)
    db.commit()
    db.refresh(rider)

    return {
        "message": "Rider registered successfully",
        "rider_id": rider.id,
        "user_id": rider.user_id,
        "vehicle_type": rider.vehicle_type,
        "capacity": rider.capacity,
        "status": rider.status
    }


# 2. Update Rider Availability
@router.patch("/{rider_id}/availability")
def update_availability(
    rider_id: str,
    status: str,
    db: Session = Depends(get_db)
):
    if status not in ["online", "offline"]:
        raise HTTPException(
            status_code=400,
            detail="Status must be online or offline"
        )

    rider = db.query(Rider).filter(
        Rider.id == rider_id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    if status == "offline" and rider.active_orders > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot go offline while active orders exist"
        )

    rider.status = status

    db.commit()
    db.refresh(rider)

    return {
        "message": "Availability updated successfully",
        "rider_id": rider.id,
        "status": rider.status
    }


# 3. Update Rider GPS Location
@router.post("/{rider_id}/location")
def update_rider_location(
    rider_id: str,
    location: RiderLocationUpdate,
    db: Session = Depends(get_db)
):
    rider = db.query(Rider).filter(
        Rider.id == rider_id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    rider.latitude = location.latitude
    rider.longitude = location.longitude
    rider.last_location_update = datetime.now(timezone.utc)

    db.commit()
    db.refresh(rider)

    return {
        "message": "Rider location updated successfully",
        "rider_id": rider.id,
        "latitude": rider.latitude,
        "longitude": rider.longitude,
        "last_location_update": rider.last_location_update
    }
