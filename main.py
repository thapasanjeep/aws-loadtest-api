"""
main.py — a small FastAPI application to be deployed on an EC2 instance
and used as a load-testing target for Locust.

WHY this app exists:
We want a server we fully control (unlike a public demo API), so we can
see genuine performance behaviour under load — fast responses, slow
responses, and CPU-bound work that degrades as concurrency rises.

The endpoints are deliberately varied:
- /            : instant health check (baseline — should always be fast)
- /fast        : returns immediately with a small JSON payload
- /slow        : sleeps 0.5s to simulate a slow downstream dependency
                 (e.g. a slow database or external API call)
- /compute     : does real CPU work (sums a large range) — this is the
                 endpoint that will visibly degrade under concurrent load,
                 because CPU is a finite resource on a t3.micro (1-2 vCPU)
- /items/{id}  : simulates fetching a resource by ID, returns it as JSON
"""

import time
from fastapi import FastAPI

# Create the FastAPI application instance.
# This 'app' object is what the web server (uvicorn) will run.
app = FastAPI(title="AWS Load Test Target API")


@app.get("/")
def health_check():
    """
    Health check endpoint.

    The simplest possible response — used to confirm the server is alive.
    Under load, this should stay fast because it does almost no work.
    Load balancers and monitoring tools typically hit an endpoint like
    this to check if a server is healthy.
    """
    return {"status": "ok", "message": "API is healthy"}


@app.get("/fast")
def fast_endpoint():
    """
    A fast endpoint that returns a small payload immediately.
    No waiting, no heavy computation. This is our 'best case' —
    response times here should stay low even under heavy load.
    """
    return {"endpoint": "fast", "data": "instant response"}


@app.get("/slow")
def slow_endpoint():
    """
    Simulates a slow operation — e.g. waiting on a slow database
    query or a sluggish third-party API.

    time.sleep(0.5) blocks for half a second before responding.

    WHY this matters for load testing: even though the SERVER isn't
    working hard (it's just waiting), each request ties up a worker
    for 0.5s. Under high concurrency, requests start queuing because
    workers are all busy waiting — so response times climb. This
    demonstrates how slow dependencies hurt throughput.
    """
    time.sleep(0.5)
    return {"endpoint": "slow", "data": "responded after 0.5s delay"}


@app.get("/compute")
def compute_endpoint():
    """
    A CPU-bound endpoint that does real work: summing a large range
    of numbers. This consumes actual processor time.

    WHY this is the most interesting endpoint under load:
    A t3.micro instance has only 1-2 vCPUs. When many requests hit
    /compute at once, they COMPETE for limited CPU. As concurrency
    rises, each request takes longer because the CPU is shared —
    response times degrade noticeably. This is the clearest possible
    demonstration of a resource bottleneck, and exactly the kind of
    finding a performance tester reports.
    """
    # Sum numbers 0 to ~5 million. Enough CPU work to be measurable,
    # not so much that a single request takes forever.
    total = sum(i for i in range(5_000_000))
    return {"endpoint": "compute", "result": total}


@app.get("/items/{item_id}")
def get_item(item_id: int):
    """
    Simulates fetching a resource by its ID — a very common REST pattern.

    item_id comes from the URL path (e.g. /items/42 → item_id = 42).
    FastAPI automatically validates it's an integer; if you pass
    /items/abc it returns a 422 error without you writing any code.

    Returns a small JSON object representing the 'item'.
    """
    return {
        "item_id": item_id,
        "name": f"Item number {item_id}",
        "in_stock": True,
    }