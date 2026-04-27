# broker.py — LRU queue broker (ROUTER/ROUTER)
#
# Responsibility: pair the next idle worker with the next pending client request.
# Everything else (inference, client logic, wire format) lives elsewhere.

import zmq

from config import BACKEND_ADDR, FRONTEND_ADDR
from protocol import READY


def _make_sockets(ctx: zmq.Context) -> tuple[zmq.Socket, zmq.Socket]:
    frontend = ctx.socket(zmq.ROUTER)
    backend = ctx.socket(zmq.ROUTER)
    frontend.bind(FRONTEND_ADDR)
    backend.bind(BACKEND_ADDR)
    return frontend, backend


def _handle_backend(backend: zmq.Socket, frontend: zmq.Socket, workers: list[bytes]) -> None:
    worker_id, _empty, *payload = backend.recv_multipart()
    workers.append(worker_id)

    if payload[0] == READY:
        print(f"[broker] worker ready: {worker_id.hex()[:6]} (pool={len(workers)})")
        return

    client_id, _empty2, *reply = payload
    frontend.send_multipart([client_id, b""] + reply)
    print(f"[broker] reply  worker={worker_id.hex()[:6]} -> client={client_id.hex()[:6]}")


def _handle_frontend(frontend: zmq.Socket, backend: zmq.Socket, workers: list[bytes]) -> None:
    client_id, _empty, *request = frontend.recv_multipart()
    worker_id = workers.pop(0)
    backend.send_multipart([worker_id, b"", client_id, b""] + request)
    print(f"[broker] dispatch client={client_id.hex()[:6]} -> worker={worker_id.hex()[:6]}")


def run() -> None:
    ctx = zmq.Context()
    frontend, backend = _make_sockets(ctx)
    poller = zmq.Poller()
    poller.register(backend, zmq.POLLIN)

    workers: list[bytes] = []
    frontend_registered = False
    print(f"[broker] frontend={FRONTEND_ADDR} backend={BACKEND_ADDR}")

    while True:
        # Only accept client requests when at least one worker is idle.
        if workers and not frontend_registered:
            poller.register(frontend, zmq.POLLIN)
            frontend_registered = True
        elif not workers and frontend_registered:
            poller.unregister(frontend)
            frontend_registered = False

        socks = dict(poller.poll())
        if backend in socks:
            _handle_backend(backend, frontend, workers)
        if frontend in socks:
            _handle_frontend(frontend, backend, workers)


if __name__ == "__main__":
    run()
