# Docker Monitoring Stack

A complete observability stack running entirely in Docker. Prometheus collects metrics from the host, containers, and a demo application. Grafana visualizes everything through a pre-built dashboard. Alertmanager handles alerts when things go wrong. One `docker-compose up` and you have production-grade monitoring running locally.

![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?logo=prometheus&logoColor=white)
![Grafana](https://img.shields.io/badge/Grafana-F46800?logo=grafana&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-0db7ed?logo=docker&logoColor=white)
![Alertmanager](https://img.shields.io/badge/Alertmanager-E6522C?logo=prometheus&logoColor=white)

---

## What's Running

Six containers, each with a clear job:

| Service | Port | Purpose |
|---------|------|---------|
| **Prometheus** | 9090 | Scrapes and stores metrics from all targets every 15 seconds |
| **Grafana** | 3000 | Pre-configured dashboard showing host, container, and app metrics |
| **Node Exporter** | 9100 | Exposes CPU, memory, disk, and network metrics from the host machine |
| **cAdvisor** | 8080 | Exposes resource usage for every running container |
| **Alertmanager** | 9093 | Routes alerts based on severity — warning vs critical get different treatment |
| **Demo App** | 8000 | A Python service that exposes custom Prometheus metrics and simulates real traffic |

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                         Docker Network                               │
│                                                                      │
│   ┌──────────────┐     scrape /metrics     ┌────────────────┐       │
│   │  Node        │◄────────────────────────│                │       │
│   │  Exporter    │  host metrics           │                │       │
│   │  :9100       │                         │   Prometheus   │       │
│   └──────────────┘                         │   :9090        │       │
│                                            │                │       │
│   ┌──────────────┐     scrape /metrics     │  - 15s scrape  │       │
│   │  cAdvisor    │◄────────────────────────│  - 15d retain  │       │
│   │  :8080       │  container metrics      │  - alert eval  │       │
│   └──────────────┘                         │                │       │
│                                            └───┬────────┬───┘       │
│   ┌──────────────┐     scrape /metrics         │        │           │
│   │  Demo App    │◄────────────────────────────┘        │           │
│   │  :8000       │  app metrics (latency,               │           │
│   │  (Python)    │   errors, request count)              │           │
│   └──────────────┘                                      │           │
│                                                         │           │
│   ┌──────────────┐     query metrics      ┌─────────────▼──┐       │
│   │  Grafana     │◄───────────────────────│  Alertmanager  │       │
│   │  :3000       │                        │  :9093         │       │
│   │              │     datasource:        │                │       │
│   │  Dashboard:  │     Prometheus         │  Routes alerts │       │
│   │  - CPU/Mem   │                        │  by severity   │       │
│   │  - Disk      │                        └────────────────┘       │
│   │  - Latency   │                                                  │
│   │  - Errors    │                                                  │
│   │  - Containers│                                                  │
│   └──────────────┘                                                  │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

```bash
# Clone the repo
git clone https://github.com/Srj0210/monitoring-stack.git
cd monitoring-stack

# Start everything
docker-compose up -d

# Check that all containers are running
docker-compose ps
```

Then open:
- **Grafana**: http://localhost:3000 (login: `admin` / `devops123`)
- **Prometheus**: http://localhost:9090
- **Alertmanager**: http://localhost:9093

The dashboard is pre-provisioned — no manual setup needed. Metrics start flowing within 30 seconds.

---

## What Gets Monitored

### Host Metrics (via Node Exporter)
CPU usage, memory consumption, disk utilization, network I/O, filesystem stats. These are the fundamentals — if your host is struggling, everything running on it suffers.

### Container Metrics (via cAdvisor)
Per-container CPU, memory, and network usage. Useful for spotting which container is eating resources. In production, this is how you catch a memory leak before it takes down the host.

### Application Metrics (via Demo App)
The demo app exposes four custom Prometheus metrics:
- **http_requests_total** — request count by endpoint and status code
- **http_request_duration_seconds** — latency histogram with percentile buckets
- **http_active_requests** — gauge of in-flight requests
- **app_info** — metadata (version, environment)

It also generates its own traffic in the background, hitting a mix of fast, slow, and error-prone endpoints. This gives you realistic-looking dashboards from the moment you start the stack.

---

## Alert Rules

Seven alert rules across three categories, already configured:

**Infrastructure**
- CPU usage above 80% for 5 minutes
- Memory usage above 85% for 5 minutes
- Disk space below 15% for 10 minutes

**Containers**
- Any monitored container goes down
- Container CPU exceeds 80% for 5 minutes

**Application**
- 5xx error rate exceeds 5% of total requests
- P95 response time exceeds 2 seconds

Alerts route through Alertmanager, which groups them by name and severity. Critical alerts have a shorter group wait (10s vs 30s) so they surface faster.

---

## Project Structure

```
monitoring-stack/
├── docker-compose.yml              # Orchestrates all 6 services
├── prometheus/
│   ├── prometheus.yml              # Scrape config — targets and intervals
│   └── alert-rules.yml             # 7 alert rules across 3 groups
├── grafana/
│   ├── provisioning/
│   │   ├── datasources/
│   │   │   └── prometheus.yml      # Auto-configures Prometheus as datasource
│   │   └── dashboards/
│   │       └── dashboards.yml      # Dashboard file provider config
│   └── dashboards/
│       └── infrastructure.json     # Pre-built 8-panel dashboard
├── alertmanager/
│   └── alertmanager.yml            # Alert routing by severity
├── demo-app/
│   ├── app.py                      # Python app with Prometheus metrics
│   └── Dockerfile
└── README.md
```

---

## The Dashboard

The Grafana dashboard has eight panels covering the full picture:

| Panel | What It Shows |
|-------|---------------|
| Request Rate | Requests per second, broken down by endpoint |
| Error Rate | Percentage of 5xx responses over time |
| P95 Latency | 95th percentile response time per endpoint |
| Active Requests | Current in-flight request count |
| CPU Usage | Host CPU utilization percentage |
| Memory Usage | Host memory utilization percentage |
| Disk Usage | Root filesystem utilization with thresholds |
| Container CPU | Per-container CPU consumption |

---

## Design Decisions

**Why Node Exporter + cAdvisor instead of just cAdvisor?**
cAdvisor only sees containers. Node Exporter sees the host. You need both to get the full picture. A container might look fine while the host disk fills up — without Node Exporter, you'd miss that.

**Why a demo app with traffic generation?**
An empty dashboard is useless for learning or demos. The built-in traffic generator creates realistic patterns — including slow responses and errors — so the dashboard looks meaningful from the first minute.

**Why file-based dashboard provisioning?**
Dashboards configured through the Grafana UI are stored in its database and lost when the container is rebuilt. File provisioning means the dashboard is version-controlled and always there.

**Why 15-second scrape interval?**
It's the Prometheus default and a good balance. Faster scraping (5s) generates more data and load. Slower scraping (60s) misses short-lived spikes. 15s catches most issues without burning resources.

---

## Extending This

**Add your own application**: Add a scrape target in `prometheus/prometheus.yml` pointing to your app's `/metrics` endpoint. If your app doesn't expose Prometheus metrics, add a client library (Python: `prometheus-client`, Node: `prom-client`, Go: `prometheus/client_golang`).

**Add Slack alerts**: Replace the webhook receiver in `alertmanager/alertmanager.yml` with a Slack incoming webhook URL. There's a commented example in the config.

**Add more dashboards**: Drop a JSON file into `grafana/dashboards/` and restart Grafana. Or import from [Grafana's dashboard library](https://grafana.com/grafana/dashboards/) — dashboard ID 1860 (Node Exporter Full) is a good one.

---

## Technologies

- **Prometheus** — metrics collection and alerting engine
- **Grafana** — visualization with auto-provisioned dashboards
- **Node Exporter** — host-level system metrics
- **cAdvisor** — container resource metrics
- **Alertmanager** — alert routing and grouping
- **Docker Compose** — single-command orchestration
- **Python** — demo application with custom metrics

---

## Author

**Suraj Maitra** — Cloud & DevOps Engineer
- GitHub: [Srj0210](https://github.com/Srj0210)
- LinkedIn: [suraj-maitra](https://linkedin.com/in/suraj-maitra-066934161)
