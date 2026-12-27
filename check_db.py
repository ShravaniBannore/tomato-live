from app.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()

tables = [
    "users",
    "restaurants",
    "riders",
    "orders",
    "payments",
    "dispatch_offers"
]

try:
    print("\nDATABASE RECORDS VERIFICATION\n")

    for table in tables:
        count = db.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar()

        print(f"{table}: {count} records")

finally:
    db.close()