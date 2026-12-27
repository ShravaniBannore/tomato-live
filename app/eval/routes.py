
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User, Rider, Restaurant
from app.auth.security import hash_password, create_access_token


router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"]
)


# ---------------------------------
# Request Schemas
# ---------------------------------

class NearLocation(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class EvalActorsRequest(BaseModel):
    riders: int = Field(ge=0, le=200)
    restaurants: int = Field(ge=0, le=100)
    customers: int = Field(ge=0, le=500)
    near: NearLocation
    rider_capacity: int = Field(default=2, ge=1, le=20)


# ---------------------------------
# Create Evaluation Actors
# ---------------------------------

@router.post("/actors")
def create_eval_actors(
    data: EvalActorsRequest,
    db: Session = Depends(get_db)
):

    # Check evaluation setting
    if not settings.ENABLE_EVAL_ENDPOINTS:
        raise HTTPException(
            status_code=404,
            detail="Evaluation endpoints are disabled"
        )

    result = {
        "riders": [],
        "restaurants": [],
        "customers": []
    }

    try:
        password_hash = hash_password("Eval@Tomato123")

        # Create User
        def create_user(role):

            user = User(
                full_name=f"Eval {role.title()}",
                email=f"eval_{role}_{uuid.uuid4().hex}@tomato.test",
                password_hash=password_hash,
                role=role,
                is_active=True
            )

            db.add(user)
            db.flush()

            return user

        # ---------------------------------
        # Create Riders
        # ---------------------------------

        for i in range(data.riders):

            user = create_user("rider")

            rider = Rider(
                user_id=user.id,
                vehicle_type="bike",
                status="available",
                capacity=data.rider_capacity,
                active_orders=0,
                latitude=data.near.lat + (i * 0.00001),
                longitude=data.near.lng + (i * 0.00001)
            )

            db.add(rider)
            db.flush()

            token = create_access_token({
                "sub": str(user.id),
                "role": "rider"
            })

            result["riders"].append({
                "id": rider.id,
                "token": token,
                "capacity": rider.capacity
            })

        # ---------------------------------
        # Create Restaurants
        # ---------------------------------

        for i in range(data.restaurants):

            user = create_user("restaurant")

            restaurant = Restaurant(
                owner_id=user.id,
                name=f"Eval Restaurant {i + 1}",
                address="Evaluation Test Location",
                is_active=True,
                latitude=data.near.lat,
                longitude=data.near.lng
            )

            db.add(restaurant)
            db.flush()

            token = create_access_token({
                "sub": str(user.id),
                "role": "restaurant"
            })

            result["restaurants"].append({
                "id": restaurant.id,
                "token": token
            })

        # ---------------------------------
        # Create Customers
        # ---------------------------------

        for i in range(data.customers):

            user = create_user("customer")

            token = create_access_token({
                "sub": str(user.id),
                "role": "customer"
            })

            result["customers"].append({
                "id": user.id,
                "token": token
            })

        # Save all records
        db.commit()

        return result

    except Exception as error:

        db.rollback()

        print(f"Evaluation actor creation failed: {error}")

        raise HTTPException(
            status_code=500,
            detail="Evaluation actor creation failed"
        )
