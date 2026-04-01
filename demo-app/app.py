from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from http.server import HTTPServer, BaseHTTPRequestHandler
import random
import time
import threading

# ---- Metrics ----
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]
)
ACTIVE_REQUESTS = Gauge(
    "http_active_requests",
    "Number of active HTTP requests"
)
APP_INFO = Gauge(
    "app_info",
    "Application metadata",
    ["version", "environment"]
)
APP_INFO.labels(version="1.0.0", environment="development").set(1)


class MetricsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        ACTIVE_REQUESTS.inc()
        start = time.time()

        if self.path == "/metrics":
            self.send_response(200)
            self.send_header("Content-Type", CONTENT_TYPE_LATEST)
            self.end_headers()
            self.wfile.write(generate_latest())
            REQUEST_COUNT.labels("GET", "/metrics", "200").inc()

        elif self.path == "/":
            # Simulate variable response time
            delay = random.uniform(0.01, 0.3)
            time.sleep(delay)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"service": "demo-app", "status": "running"}')
            REQUEST_COUNT.labels("GET", "/", "200").inc()

        elif self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status": "healthy"}')
            REQUEST_COUNT.labels("GET", "/health", "200").inc()

        elif self.path == "/slow":
            # Simulate slow endpoint
            time.sleep(random.uniform(1.0, 3.0))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"result": "slow response"}')
            REQUEST_COUNT.labels("GET", "/slow", "200").inc()

        elif self.path == "/error":
            # Simulate errors
            if random.random() < 0.7:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b'{"error": "internal server error"}')
                REQUEST_COUNT.labels("GET", "/error", "500").inc()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"result": "ok"}')
                REQUEST_COUNT.labels("GET", "/error", "200").inc()

        else:
            self.send_response(404)
            self.end_headers()
            REQUEST_COUNT.labels("GET", self.path, "404").inc()

        duration = time.time() - start
        REQUEST_DURATION.labels("GET", self.path).observe(duration)
        ACTIVE_REQUESTS.dec()

    def log_message(self, format, *args):
        pass  # Suppress default logging


def generate_traffic():
    """Background thread to generate realistic traffic patterns."""
    import urllib.request
    endpoints = ["/", "/", "/", "/health", "/slow", "/error"]
    while True:
        try:
            ep = random.choice(endpoints)
            urllib.request.urlopen(f"http://localhost:8000{ep}")
        except Exception:
            pass
        time.sleep(random.uniform(0.5, 3.0))


if __name__ == "__main__":
    # Start background traffic generator
    traffic_thread = threading.Thread(target=generate_traffic, daemon=True)
    traffic_thread.start()

    server = HTTPServer(("0.0.0.0", 8000), MetricsHandler)
    print("Demo app running on :8000 | Metrics at /metrics")
    server.serve_forever()
