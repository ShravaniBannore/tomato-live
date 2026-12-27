from sqlalchemy import text
from app.database import SessionLocal

db = SessionLocal()

try:
    print("\n--- RESTAURANTS ---")
    restaurants = db.execute(
        text("SELECT * FROM restaurants")
    ).mappings().all()

    for r in restaurants:
        print(dict(r))

    print("\n--- CUSTOMERS ---")
    customers = db.execute(
        text("SELECT id, full_name, email, role FROM users WHERE role='customer'")
    ).mappings().all()

    for c in customers:
        print(dict(c))

finally:
    db.close()