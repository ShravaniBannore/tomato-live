
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    String,
    Boolean,
    Integer,
    ForeignKey,
    Numeric,
    DateTime,
    UniqueConstraint,
    CheckConstraint,
    Float,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


# ==========================================
# COMMON FUNCTIONS
# ==========================================

def generate_id():
    return str(uuid.uuid4())


def current_time():
    return datetime.now(timezone.utc)


# ==========================================
# USER MODEL
# ==========================================

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    # Relationships

    restaurants: Mapped[list["Restaurant"]] = relationship(
        back_populates="owner"
    )

    rider_profile: Mapped["Rider | None"] = relationship(
        back_populates="user",
        uselist=False
    )

    customer_orders: Mapped[list["Order"]] = relationship(
        back_populates="customer",
        foreign_keys="Order.customer_id"
    )


# ==========================================
# RESTAURANT MODEL
# ==========================================

class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    owner_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    address: Mapped[str] = mapped_column(
        String(300),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    # Relationships

    owner: Mapped["User"] = relationship(
        back_populates="restaurants"
    )

    orders: Mapped[list["Order"]] = relationship(
        back_populates="restaurant"
    )


# ==========================================
# RIDER MODEL
# ==========================================

class Rider(Base):
    __tablename__ = "riders"

    __table_args__ = (
        CheckConstraint(
            "capacity > 0",
            name="check_rider_capacity"
        ),
        CheckConstraint(
            "active_orders >= 0",
            name="check_rider_active_orders"
        ),
        CheckConstraint(
            "active_orders <= capacity",
            name="check_rider_order_capacity"
        ),
        CheckConstraint(
            "latitude IS NULL OR "
            "(latitude >= -90 AND latitude <= 90)",
            name="check_rider_latitude"
        ),
        CheckConstraint(
            "longitude IS NULL OR "
            "(longitude >= -180 AND longitude <= 180)",
            name="check_rider_longitude"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    vehicle_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="offline",
        nullable=False,
        index=True
    )

    capacity: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )

    active_orders: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    # GPS location

    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    last_location_update: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships

    user: Mapped["User"] = relationship(
        back_populates="rider_profile"
    )

    orders: Mapped[list["Order"]] = relationship(
        back_populates="rider",
        foreign_keys="Order.rider_id"
    )

    dispatch_offers: Mapped[list["DispatchOffer"]] = relationship(
        back_populates="rider"
    )


# ==========================================
# ORDER MODEL
# ==========================================

class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
        UniqueConstraint(
            "customer_id",
            "idempotency_key",
            name="uq_order_customer_idempotency"
        ),

        CheckConstraint(
            "total_amount >= 0",
            name="check_order_total_amount"
        ),

        Index(
            "ix_orders_status_created",
            "status",
            "created_at"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    customer_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    restaurant_id: Mapped[str] = mapped_column(
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True
    )

    rider_id: Mapped[str | None] = mapped_column(
        ForeignKey("riders.id"),
        nullable=True,
        index=True
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    delivery_address: Mapped[str] = mapped_column(
        String(300),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
        index=True
    )

    idempotency_key: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    # Relationships

    customer: Mapped["User"] = relationship(
        back_populates="customer_orders",
        foreign_keys=[customer_id]
    )

    restaurant: Mapped["Restaurant"] = relationship(
        back_populates="orders"
    )

    rider: Mapped["Rider | None"] = relationship(
        back_populates="orders",
        foreign_keys=[rider_id]
    )

    payment: Mapped["Payment | None"] = relationship(
        back_populates="order",
        uselist=False
    )

    dispatch_offers: Mapped[list["DispatchOffer"]] = relationship(
        back_populates="order"
    )


# ==========================================
# PAYMENT MODEL
# ==========================================

class Payment(Base):
    __tablename__ = "payments"

    __table_args__ = (
        CheckConstraint(
            "amount >= 0",
            name="check_payment_amount"
        ),

        UniqueConstraint(
            "order_id",
            name="uq_payment_order"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    idempotency_key: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    provider_reference: Mapped[str | None] = mapped_column(
        String(150),
        unique=True,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    # Relationships

    order: Mapped["Order"] = relationship(
        back_populates="payment"
    )


# ==========================================
# DISPATCH OFFER MODEL
# ==========================================

class DispatchOffer(Base):
    __tablename__ = "dispatch_offers"

    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "rider_id",
            name="uq_dispatch_order_rider"
        ),

        Index(
            "ix_dispatch_status_expiry",
            "status",
            "expires_at"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False,
        index=True
    )

    rider_id: Mapped[str] = mapped_column(
        ForeignKey("riders.id"),
        nullable=False,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    # Relationships

    order: Mapped["Order"] = relationship(
        back_populates="dispatch_offers"
    )

    rider: Mapped["Rider"] = relationship(
        back_populates="dispatch_offers"
    )
