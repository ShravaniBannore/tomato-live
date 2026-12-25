from app.database import Base, engine

# Import all models
from app.models import (
    User,
    Restaurant,
    Rider,
    Order,
    Payment,
    DispatchOffer
)


def init_db():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database tables created successfully!")