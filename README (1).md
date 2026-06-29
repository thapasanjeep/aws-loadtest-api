# AWS Load Testing Project — FastAPI on EC2 + Cloud-Based Load Generation

A hands-on performance-testing project that combines **API development**, **AWS cloud deployment**, and **Locust load testing**. Built as part of preparing for the AWS Certified Solutions Architect – Associate certification, it demonstrates the full loop: build an API, deploy it on cloud infrastructure, load-test it, and analyse the results.

## What this project demonstrates

- Building a REST API with **FastAPI** and running it with **uvicorn**
- Provisioning and configuring an **AWS EC2** instance (Security Groups, key-pair SSH access, least-privilege networking)
- Deploying and running an application on a Linux cloud server
- **Load testing** with Locust, both from a local machine and from a cloud server
- Reading and interpreting performance results (percentiles, throughput, resource bottlenecks)

---

## Architecture

```
Part 1 — Test my own API:
  Laptop (Locust)  ──HTTP load──►  EC2 t3.micro (FastAPI app, port 8000)
     Perth                            AWS Sydney (ap-southeast-2)

Part 2 — Cloud-based load generation:
  EC2 t3.micro (Locust, headless)  ──HTTP load──►  restful-booker API
     AWS Sydney                                       (Heroku cloud)
```

---

## Part 1 — Build, deploy, and load-test a FastAPI app

A small FastAPI app (`main.py`) was deployed on an EC2 t3.micro instance and load-tested with Locust (`locustfile.py`). The endpoints were deliberately designed with different performance characteristics:

| Endpoint | Behaviour | Purpose |
|---|---|---|
| `/` (health) | instant | baseline health check |
| `/fast` | instant | best-case response |
| `/items/{id}` | instant | typical resource lookup |
| `/slow` | 0.5s delay | simulates a slow dependency |
| `/compute` | CPU-bound | reveals CPU bottlenecks under load |

### Results — response time degradation under load

Median response times, 10 users vs 100 users (t3.micro, 2 vCPU):

| Endpoint | 10 users | 100 users | 99th %ile @ 100 users |
|---|---|---|---|
| `/` (health) | 60ms | 210ms | 1500ms |
| `/fast` | 58ms | 230ms | 1500ms |
| `/items/{id}` | 58ms | 220ms | 1500ms |
| `/compute` | 330ms | 860ms | **2100ms** |
| `/slow` | 560ms | 730ms | 1800ms |

### Key finding

Under load, **the CPU-bound `/compute` endpoint degraded the entire application**, not just itself. On a 2-vCPU instance, concurrent compute requests saturated the CPU, starving even the lightweight endpoints of processing time — so `/fast` and `/health` also slowed dramatically. This demonstrates how a single expensive endpoint can become a system-wide bottleneck when infrastructure is undersized.

**Real-world fix:** scale vertically (larger instance) or horizontally (Auto Scaling group behind a load balancer).

---

## Part 2 — Cloud-based load generation

To demonstrate professional load-testing practice, Locust was also run **from the EC2 instance** (headless mode) against the public `restful-booker` API, instead of from a local machine.

### Results — same test, different load origin

| Load generated from | Median (booking operations) |
|---|---|
| Laptop (Perth, home/office network) | ~270ms |
| EC2 (AWS Sydney, cloud backbone) | ~217ms |

### Key finding

The **same test against the same target produced ~20% faster response times when run from EC2**, due to AWS's superior network path. This illustrates why serious load testing is run from cloud servers in chosen regions — to remove the single-machine bottleneck and to test from where infrastructure or users actually are. This approach also scales to distributed load testing across multiple instances for high-volume simulation.

The full Locust HTML report from the EC2 run is included as `booker_report.html` (1643 requests, 0 failures).

---

## Files

| File | Description |
|---|---|
| `main.py` | The FastAPI application (deployed on EC2) |
| `locustfile.py` | Locust test for the FastAPI app |
| `booker_locust.py` | Locust test for restful-booker (run from EC2) |
| `requirements.txt` | Python dependencies (fastapi, uvicorn) |
| `booker_report.html` | HTML report from the EC2-based load test |

---

## How to run

### Deploy the FastAPI app on EC2
```bash
# On the EC2 instance:
pip3 install fastapi uvicorn
nohup uvicorn main:app --host 0.0.0.0 --port 8000 > app.log 2>&1 &
```

### Load-test from a local machine
```bash
pip install locust
locust -f locustfile.py --host=http://<EC2_PUBLIC_IP>:8000
# Open http://localhost:8089
```

### Load-test from EC2 (headless, with HTML report)
```bash
# On the EC2 instance:
pip3 install locust
locust -f booker_locust.py \
  --host=https://restful-booker.herokuapp.com \
  --headless --users 20 --spawn-rate 5 --run-time 1m \
  --html booker_report.html
```

---

## Skills demonstrated

API development (FastAPI) · AWS EC2 · Security Groups & networking · Linux server administration · SSH deployment · Locust performance testing · Headless/CI-style test execution · Performance analysis (percentiles, throughput, bottleneck diagnosis) · Cloud-based load generation
