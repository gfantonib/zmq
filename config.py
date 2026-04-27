# config.py — shared knobs for broker/worker
FRONTEND_ADDR = "tcp://127.0.0.1:5555"
BACKEND_ADDR = "tcp://127.0.0.1:5556"

NUM_WORKERS = 3
MIN_LATENCY_MS = 50
MAX_LATENCY_MS = 500

MODEL_NAMES = ("tiny_v1", "fast_v2", "accurate_v3")
