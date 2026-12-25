from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class OrderCreate(BaseModel):
    restaurant_id: str
    total_amount: Decimal = Field(gt=0)
    delivery_address: str = Field(min_length=5, max_length=300)


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer_id: str
    restaurant_id: str
    rider_id: str | None
    total_amount: Decimal
    delivery_address: str
    status: str
    created_at: datetime
