
from locust import HttpUser, task, between
import uuid


RESTAURANT_ID = "0c5472b2-1a8e-416d-9f99-5867c1a2989e"


class TomatoUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.email = f"load_{uuid.uuid4().hex[:10]}@test.com"
        self.password = "LoadTest@123"

        register = self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Load Test User",
                "email": self.email,
                "password": self.password,
                "role": "customer"
            }
        )

        if register.status_code not in (200, 201):
            self.token = None
            return

        login = self.client.post(
            "/api/auth/login",
            json={
                "email": self.email,
                "password": self.password
            }
        )

        if login.status_code == 200:
            self.token = login.json().get("access_token")
        else:
            self.token = None

    @task
    def create_order(self):
        if not self.token:
            return

        self.client.post(
            "/api/orders",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Idempotency-Key": str(uuid.uuid4())
            },
            json={
                "restaurant_id": RESTAURANT_ID,
                "total_amount": "250.00",
                "delivery_address": "Pune, Maharashtra"
            },
            name="/api/orders"
        )
