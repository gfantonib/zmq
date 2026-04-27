# worker.py — DEALER worker that connects to the broker backend.
#
# Runs NUM_WORKERS processes (spawned by __main__) so load balancing is visible.

import multiprocessing as mp
import os
import random
import time
import uuid

import zmq

from config import BACKEND_ADDR, MAX_LATENCY_MS, MIN_LATENCY_MS, MODEL_NAMES, NUM_WORKERS
from protocol import READY, Response, decode_request, encode_response


def _connect(ctx: zmq.Context, identity: str) -> zmq.Socket:
    sock = ctx.socket(zmq.DEALER)
    sock.setsockopt(zmq.IDENTITY, identity.encode())
    sock.connect(BACKEND_ADDR)
    return sock


def _announce_ready(sock: zmq.Socket) -> None:
    sock.send_multipart([b"", READY])


def _infer(value: float) -> tuple[float, str, int]:
    """Fake inference: random model, variable latency."""
    model = random.choice(MODEL_NAMES)
    latency_ms = random.randint(MIN_LATENCY_MS, MAX_LATENCY_MS)
    time.sleep(latency_ms / 1000.0)
    prediction = value * 2 if model == "tiny_v1" else value * value
    return prediction, model, latency_ms


def _handle_one(sock: zmq.Socket, identity: str) -> None:
    _empty, client_id, _empty2, raw = sock.recv_multipart()
    req = decode_request(raw)
    prediction, model, latency_ms = _infer(req.value)
    resp = Response(
        prediction=prediction,
        model=model,
        worker_id=identity,
        latency_ms=latency_ms,
    )
    sock.send_multipart([b"", client_id, b"", encode_response(resp)])
    print(f"[worker {identity}] value={req.value} model={model} latency={latency_ms}ms")


def run_worker(index: int) -> None:
    identity = f"w{index}-{uuid.uuid4().hex[:4]}"
    ctx = zmq.Context()
    sock = _connect(ctx, identity)
    _announce_ready(sock)
    print(f"[worker {identity}] pid={os.getpid()} connected to {BACKEND_ADDR}")
    while True:
        _handle_one(sock, identity)


def main() -> None:
    procs = [mp.Process(target=run_worker, args=(i,)) for i in range(NUM_WORKERS)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()


if __name__ == "__main__":
    main()
