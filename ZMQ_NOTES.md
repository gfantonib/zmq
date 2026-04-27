# ZMQ Study — Broker + Workers Demo

A small playground showing why ZeroMQ is more than "sockets with JSON".
Go clients send inference requests to a Python broker that load-balances
across a pool of Python worker processes.

## Topology

```
   client-0 (REQ) ─┐
   client-1 (REQ) ─┼─► tcp://127.0.0.1:5555 (ROUTER, frontend) ┐
   client-2 (REQ) ─┘                                            │
                                                      broker.py │ LRU queue
                                                                │
   worker-0 (DEALER) ◄─┐                                        │
   worker-1 (DEALER) ◄─┼─ tcp://127.0.0.1:5556 (ROUTER, backend)┘
   worker-2 (DEALER) ◄─┘
```

- **Frontend ROUTER** — clients connect here. ROUTER adds the client's
  identity as the first frame of every incoming message, so replies can
  be routed back to the exact client that asked.
- **Backend ROUTER** — workers connect here. Same trick in reverse: the
  broker knows which worker replied.
- **LRU queue** — the broker keeps a FIFO list of idle workers. New
  client requests are only read from the frontend when at least one
  worker is free. That is backpressure for free.

## Files

| File                          | Role                                               |
| ----------------------------- | -------------------------------------------------- |
| `config.py`                   | Shared addrs + `NUM_WORKERS`, latency, model names |
| `protocol.py`                 | Wire format, `Request`/`Response`, `READY` byte    |
| `broker.py`                   | ROUTER/ROUTER broker, LRU queue                    |
| `worker.py`                   | DEALER workers, fake inference, spawned via `mp`   |
| `client.go`                   | Spawns `NUM_CLIENTS` goroutines, each a REQ client |
| `internal/zmqx/config.go`     | Go-side macros (`NumClients`, `ReqsPerClient`…)    |
| `internal/zmqx/types.go`      | `Request` / `Response` structs                     |
| `internal/zmqx/client.go`     | Thin REQ-socket wrapper                            |

## Wire format

Each hop adds or strips ZMQ frames. Full trace for one request:

```
REQ client sends:
    [ {"value": 3.14} ]

Frontend ROUTER receives (prepends client identity + empty delimiter):
    [ client_id, "", {"value": 3.14} ]

Broker forwards to chosen worker via backend ROUTER:
    [ worker_id, "", client_id, "", {"value": 3.14} ]

DEALER worker receives (its identity frame is stripped):
    [ "", client_id, "", {"value": 3.14} ]

Worker replies:
    [ "", client_id, "", {"prediction": 6.28, "model": "tiny_v1", ...} ]

Backend ROUTER receives (prepends worker id):
    [ worker_id, "", client_id, "", {...} ]

Broker forwards to frontend:
    [ client_id, "", {...} ]

REQ client receives (identity + delimiter stripped):
    [ {...} ]
```

The empty-frame delimiter is ZMQ's way of separating the routing envelope
from the payload. REQ/REP sockets add/strip it automatically; ROUTER/DEALER
don't, which is why the broker has to juggle `b""` frames explicitly.

## Why this is better than the original one-client-one-server REQ/REP

The original `server.py` + `client.go` worked, but hid every reason to
pick ZMQ over plain TCP or HTTP.

| Concern            | Original REQ/REP                | Broker + DEALER workers                           |
| ------------------ | ------------------------------- | ------------------------------------------------- |
| Concurrency        | one client blocks the server    | N workers serve N clients in parallel             |
| Load balancing     | none                            | LRU queue picks the least-recently-busy worker    |
| Worker crash       | client stuck forever            | broker just stops sending to dead worker          |
| Adding capacity    | restart server                  | start another `worker.py` process, it joins pool  |
| Client doesn't care which worker answers | N/A          | that's the whole point — location transparency   |
| Backpressure       | none                            | frontend unregistered when all workers busy       |

## What the logs show

- `[broker] worker ready: w0-ab12 (pool=3)` — worker announced itself
  with the `READY` sentinel frame.
- `[broker] dispatch client=xxxxxx -> worker=w1-...` — LRU pick.
- `[worker w1-...] value=4.2 model=fast_v2 latency=320ms` — fake
  inference. Different models per request because it is picked randomly
  per call.
- `[client-2] #3 ... worker=w0-ab12 latency=210ms` — client sees which
  worker answered and how long it took.

If you watch the logs with `NUM_WORKERS=3` and `NUM_CLIENTS=3`, you will
see the three clients' requests interleaved across workers — clear
evidence the broker is doing its job.

## Running

```bash
# terminal 1
uv run python broker.py

# terminal 2
uv run python worker.py

# terminal 3
go run .
```

Change counts by editing:

- `config.py` → `NUM_WORKERS`
- `internal/zmqx/config.go` → `NumClients`, `ReqsPerClient`

## What this demo still does not show

- **Heartbeats / worker death detection** — real brokers (Paranoid
  Pirate pattern) send periodic pings.
- **Multipart binary payloads** — we still JSON-encode everything.
  Real ML services send raw tensor bytes as a separate frame.
- **PUB/SUB** — e.g. a monitor subscribing to worker latencies, or
  a model-update channel.
- **Reconnection / RCVTIMEO** — the REQ client will hang forever if
  the broker dies mid-request.

Those are the next experiments.
