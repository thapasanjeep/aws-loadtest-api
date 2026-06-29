"""
locustfile.py — Locust load test targeting the FastAPI app deployed on EC2.

This reuses everything you learned in your restful-booker-locust-tests
project, but now points at YOUR OWN server running on AWS EC2.

The key difference from testing a public demo API: because you control
this server (a t3.micro with limited CPU), you'll see REAL performance
degradation under load — especially on the /compute endpoint. That's the
whole point: a meaningful performance story you can explain in an interview.

We use task weights to create a realistic traffic mix:
- Lots of fast/health requests (like real apps — mostly cheap calls)
- Fewer slow and compute requests (the expensive ones)
This mirrors real traffic, where heavy operations are a minority.
"""

from locust import HttpUser, task, between


class APIUser(HttpUser):
    """
    Simulates one user hitting the FastAPI app.
    Each virtual user picks a task (weighted) and waits 1-3s between them.
    """

    wait_time = between(1, 3)

    @task(5)  # weight 5 — called most often (cheap health checks dominate)
    def health(self):
        """Hit the health check endpoint. Should stay fast under load."""
        self.client.get("/", name="/ (health)")

    @task(4)  # weight 4 — also common
    def fast(self):
        """Hit the fast endpoint. Best-case response times."""
        self.client.get("/fast", name="/fast")

    @task(3)  # weight 3 — fetch an item by ID
    def get_item(self):
        """
        Hit /items/{id}. We use a fixed ID for simplicity, but you could
        randomise it. Tests the common 'fetch resource by ID' pattern.
        """
        self.client.get("/items/42", name="/items/{id}")

    @task(2)  # weight 2 — less frequent, simulates a slow dependency
    def slow(self):
        """
        Hit the slow endpoint (0.5s server-side delay).
        Watch how response times here behave as user count rises —
        workers get tied up waiting, so latency climbs under concurrency.
        """
        self.client.get("/slow", name="/slow")

    @task(1)  # weight 1 — least frequent, but the heaviest
    def compute(self):
        """
        Hit the CPU-bound endpoint. THIS is the one to watch.
        On a 1-2 vCPU t3.micro, concurrent /compute requests fight over
        the CPU, so response times here should degrade most dramatically
        as load increases. This is your headline performance finding.
        """
        self.client.get("/compute", name="/compute")