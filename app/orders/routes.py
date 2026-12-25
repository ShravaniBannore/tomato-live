
from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    status
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, User
from app.auth.dependencies import require_role as require_roles
from app.orders.schemas import OrderCreate, OrderResponse
from app.orders.service import create_order


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED
)
def place_order(
    data: OrderCreate,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=100
    ),
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):

    try:
        order = create_order(
            data=data,
            customer_id=current_user.id,
            idempotency_key=idempotency_key,
            db=db
        )

        return order

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


@router.get(
    "",
    response_model=list[OrderResponse]
)
def get_my_orders(
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):

    orders = db.scalars(
        select(Order)
        .where(Order.customer_id == current_user.id)
        .order_by(Order.created_at.desc())
    ).all()

    return orders


@router.get(
    "/{order_id}",
    response_model=OrderResponse
)
def get_order(
    order_id: str,
    current_user: User = Depends(require_roles("customer")),
    db: Session = Depends(get_db)
):

    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.customer_id == current_user.id
        )
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order
