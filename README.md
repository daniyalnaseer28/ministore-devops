# MiniStore – Automated Microservices CI/CD with Jenkins, Docker, Kubernetes, Prometheus & Grafana

CSC336 Lab Project – M Daniyal Naseer (FA23-BSE-117)

## Architecture
```
 Browser ──► frontend (Flask, :5000, NodePort 30080)
                │            │
                ▼            ▼
        user-service    product-service ──► user-service   (validates product owner)
          (:5001)          (:5002)
                └─────┬──────┘
                      ▼
              PostgreSQL 16 (PV + PVC)
```
| Service | Purpose | Port |
|---|---|---|
| frontend | Web UI; calls both APIs | 5000 |
| user-service | REST API for users | 5001 |
| product-service | REST API for products; calls user-service; CPU-heavy `/api/products/report` (HPA target) | 5002 |
| postgres | Persistent storage | 5432 |

Every service exposes `/health` and Prometheus metrics at `/metrics`.

## Repository layout
| Path | Contents |
|---|---|
| `services/*/` | Source code, Dockerfile, unit tests (pytest) |
| `tests/functional/` | Selenium WebDriver end-to-end tests |
| `docker-compose.yml` | Temporary environment for functional tests |
| `k8s/` | Namespace, Deployments, Services, PV, PVC, Secret, HPA |
| `monitoring/` | kube-prometheus-stack values, ServiceMonitor, Grafana dashboard |
| `load/locustfile.py` | Locust workload |
| `scripts/` | HPA load ramp, rollout availability check, port exposure, Locust launcher |
| `Jenkinsfile` | 8-stage CI/CD pipeline |

## Pipeline stages
1. Code Fetch → 2. Code Build (Docker agent) → 3. Unit Testing → 4. Docker Image Creation (DockerHub)
→ 5. Functional Testing (Selenium) → 6. Kubernetes Deployment → 7. Prometheus/Grafana → 8. Cleanup

## DockerHub images
- `daniyalnaseer/ministore-user-service:v<build>`
- `daniyalnaseer/ministore-product-service:v<build>`
- `daniyalnaseer/ministore-frontend:v<build>`
