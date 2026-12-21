"""Locust workload for MiniStore (browse, report, add users).

Run from the EC2 host:  bash scripts/run-locust.sh
Then open http://<EC2-IP>:8089
"""
import uuid

from locust import HttpUser, between, task


class StoreVisitor(HttpUser):
    wait_time = between(1, 2)

    @task(5)
    def browse_home(self):
        self.client.get("/", name="GET / (home)")

    @task(3)
    def view_report(self):
        # Frontend -> product-service report (CPU heavy, drives the HPA)
        self.client.get("/report", name="GET /report")

    @task(1)
    def add_user(self):
        tag = uuid.uuid4().hex[:8]
        self.client.post("/users", data={"name": f"load-{tag}", "email": f"{tag}@load.test"},
                         name="POST /users")
