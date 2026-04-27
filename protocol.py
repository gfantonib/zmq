# protocol.py — wire format + frame helpers
#
# REQ client frames (after ZMQ strips/adds delimiter):
#   [ request_json ]
#
# Broker frontend (ROUTER) sees:
#   [ client_id, b"", request_json ]
#
# Broker -> backend (ROUTER->DEALER worker):
#   [ worker_id, b"", client_id, b"", request_json ]
#
# Worker DEALER recv sees (identity stripped by DEALER):
#   [ b"", client_id, b"", request_json ]
#
# Worker reply back to broker:
#   [ b"", client_id, b"", response_json ]
#
# Broker -> frontend:
#   [ client_id, b"", response_json ]

import json
from dataclasses import dataclass, asdict

READY = b"\x01"


@dataclass
class Request:
    value: float


@dataclass
class Response:
    prediction: float
    model: str
    worker_id: str
    latency_ms: int


def decode_request(raw: bytes) -> Request:
    d = json.loads(raw.decode())
    return Request(value=float(d["value"]))


def encode_response(resp: Response) -> bytes:
    return json.dumps(asdict(resp)).encode()
