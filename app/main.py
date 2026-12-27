
from fastapi import FastAPI

from app.auth.routes import router as auth_router
from app.orders.routes import router as orders_router
from app.riders.router import router as rider_router
from app.dispatch.routes import router as dispatch_router
from app.tracking.routes import router as tracking_router
from app.payments.routes import router as payment_router
from app.eval.routes import router as eval_router

app = FastAPI(
    title="Tomato Live API",
    version="1.0.0",
    description="Order Dispatch and Live Tracking System"
)


# Register API routers
app.include_router(auth_router)
app.include_router(orders_router)
app.include_router(rider_router)
app.include_router(dispatch_router)
app.include_router(tracking_router)
app.include_router(payment_router)
app.include_router(eval_router)

@app.get("/")
def root():
    return {
        "message": "Tomato Live API is running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }
