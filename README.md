# FastAPI Redis Rate Limiter

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-Lua%20scripts-DC382D?logo=redis&logoColor=white)
![pytest](https://img.shields.io/badge/tested%20with-pytest-0A9EDC?logo=pytest&logoColor=white)

A per-user API rate limiter built with FastAPI and Redis. Two algorithms, **Fixed Window Counter** and **Token Bucket**, are written from scratch (no rate-limiting packages) as Redis Lua scripts, so every check-and-update runs atomically inside Redis.

100 simultaneous requests against a quota of 10 give exactly 10 × `200 OK` and 90 × `429 Too Many Requests`, even when the traffic is split across two API instances. Counters live in Redis, so they survive server restarts.

## Highlights

- **Two hand-written algorithms**: Fixed Window Counter and Token Bucket, selectable per user.
- **Per-user limits**: users are identified by an `X-API-Key` header, and each user has their own counters, limit, window and algorithm.
- **Admin-only configuration**: only the admin key can change limits, so no user can change another user's quota.
- **Race-free under concurrency**: each decision is a single Lua script that Redis executes atomically.
- **Shared, persistent state**: several API instances enforce one shared limit, and restarts don't reset counters.
- **Computed `Retry-After`**: derived from the window's remaining TTL or the token refill rate, never hardcoded.
- **Rate-limit headers**: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Algorithm` and `Retry-After`.
- **Built-in dashboard**: a browser page that fires concurrent requests and charts 200 vs 429 responses.
- **Bilingual errors**: every error response carries an English and a Marathi message.

## How it works

```mermaid
sequenceDiagram
    participant C as Client
    participant A as FastAPI instance
    participant R as Redis
    C->>A: GET /api/data with X-API-Key
    A->>A: Resolve API key to user_id
    A->>R: HGETALL rate_config:user_id
    R-->>A: limit, window_seconds, algorithm
    A->>R: EVAL Lua script (check and update in one step)
    R-->>A: allowed, remaining, retry_after
    alt allowed
        A-->>C: 200 OK with X-RateLimit headers
    else quota used up
        A-->>C: 429 Too Many Requests with Retry-After
    end
```

1. The `X-API-Key` header is mapped to a `user_id` on the server. Clients never send their own user ID, so they can't pose as someone else.
2. The user's config is read from the Redis hash `rate_config:{user_id}`. Users without a config get the default: 10 requests per 60 seconds with Token Bucket.
3. The selected algorithm runs as one `EVAL` call. Redis runs a Lua script as a single atomic operation, so no other request can slip in between reading the counter and updating it. This holds across coroutines, worker processes and separate API instances.
4. The API answers `200` with rate-limit headers, or `429` with `Retry-After`.

| Redis key | Type | Holds |
|---|---|---|
| `rate_config:{user_id}` | hash | `limit`, `window_seconds`, `algorithm` |
| `rate_limit:fixed:{user_id}` | string with TTL | Fixed Window request counter |
| `rate_limit:token:{user_id}` | hash | Token Bucket `tokens` and `last_refill` |

## Algorithms

Both live in [`app/services/rate_limiter.py`](app/services/rate_limiter.py).

### Fixed Window Counter

- The first request creates a counter that expires after `window_seconds` (`INCR` + `PEXPIRE`). The window starts at the user's first request.
- Each allowed request increments the counter. Once it reaches `limit`, requests are rejected until the key expires.
- Rejected requests don't increment the counter or extend the window.
- `Retry-After` is the key's remaining lifetime (`PTTL`), rounded up to whole seconds.

### Token Bucket

- Each user has a bucket holding up to `limit` tokens, refilled continuously at `limit / window_seconds` tokens per second.
- Each request spends one token. With less than one token left, the request is rejected.
- The current time comes from Redis (`TIME`), so instances with different clocks still agree.
- `Retry-After` is the time until the next whole token: `ceil((1 - tokens) / refill_rate)`. At 5 requests per minute, a token comes back every 12 seconds.
- Idle buckets expire after two windows. A bucket refills completely within one window, so an expired bucket behaves exactly like a full one.

### Which one handles sudden bursts better?

**Token Bucket.**

| | Fixed Window Counter | Token Bucket |
|---|---|---|
| Largest burst | Close to **2 × limit** within a few seconds around a window boundary | Never more than `limit` (the bucket capacity) at once |
| Recovery | Nothing until the window ends, then the whole quota at once | Gradual, one token every `window_seconds / limit` seconds |
| Traffic after a burst | Stop-and-go waves at every window reset | Smoothed to the average rate |
| Redis state | One integer with a TTL | A small hash (tokens, last refill time) |
| Good fit | Simple quotas that are easy to explain, like "100 per hour" | APIs that must absorb short spikes while protecting the server |

Token Bucket controls two things separately: how large a burst may be (bucket capacity) and the sustained rate (refill speed). A sudden spike is absorbed up to the bucket size, and anything beyond that is held to the average rate. Fixed Window only counts requests per window. A client that sends most of its quota at the end of one window and the full quota again at the start of the next gets nearly twice the intended load through in a few seconds, which is exactly the kind of spike a rate limiter is meant to stop. Fixed Window still makes sense when you want the simplest logic and the smallest Redis footprint.

## Getting started

### Prerequisites

- Python 3.11+ (developed and tested on Python 3.15)
- A running Redis server, for example with Docker:

  ```bash
  docker run -d --name redis -p 6379:6379 redis:8
  ```

### Install and run

```bash
git clone https://github.com/DivyeshPotawde/fastapi-redis-rate-limiter.git
cd fastapi-redis-rate-limiter

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # optional; Windows: copy .env.example .env
uvicorn app.main:app --reload
```

| URL | What you get |
|---|---|
| http://127.0.0.1:8000/docs | Swagger UI. Click **Authorize** and paste an API key. |
| http://127.0.0.1:8000/dashboard | Concurrency test dashboard |
| http://127.0.0.1:8000/health | Health check |

`REDIS_URL` defaults to `redis://localhost:6379/0`.

## API reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | none | Health check |
| `GET` | `/api/data` | any valid key | Sample protected endpoint. Each call uses one request from the caller's quota. |
| `GET` | `/api/status` | any valid key | The caller's configured limit, window and algorithm |
| `POST` | `/api/config` | admin key | Set a user's limit, window and algorithm |
| `POST` | `/api/test/reset/{user_id}` | admin key | Clear a user's counters (testing helper) |
| `GET` | `/dashboard` | none | Browser UI for concurrency tests |

### Demo API keys

Send the key in the `X-API-Key` header. The keys are defined in [`app/core/config.py`](app/core/config.py).

| API key | user_id | Role |
|---|---|---|
| `demo-user-101-key` | `user_101` | user |
| `demo-user-102-key` | `user_102` | user |
| `demo-user-103-key` | `user_103` | user |
| `demo-user-104-key` | `user_104` | user |
| `demo-user-105-key` | `user_105` | user |
| `demo-admin-key` | `admin` | admin |

### Set a user's limit (admin only)

```bash
curl -X POST http://127.0.0.1:8000/api/config \
  -H "X-API-Key: demo-admin-key" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user_101", "limit": 5, "window_seconds": 60, "algorithm": "fixed_window"}'
```

| Field | Allowed values |
|---|---|
| `user_id` | Any non-empty string |
| `limit` | 1 to 10000 |
| `window_seconds` | 1 to 86400 |
| `algorithm` | `fixed_window` or `token_bucket` (default) |

A user key gets `403 ADMIN_ACCESS_DENIED`, and an invalid body gets `422`.

### Call the protected endpoint

```bash
curl -i http://127.0.0.1:8000/api/data -H "X-API-Key: demo-user-101-key"
```

With `user_101` set to 5 requests per minute, the 5th request succeeds:

```http
HTTP/1.1 200 OK
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 0
X-RateLimit-Algorithm: fixed_window
```

```json
{
  "message": "Request successful!",
  "user_id": "user_101",
  "rate_limit": {
    "allowed": true,
    "limit": 5,
    "used": 5,
    "remaining": 0,
    "retry_after": 42,
    "algorithm": "fixed_window"
  }
}
```

The 6th request is rejected:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 42
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 0
X-RateLimit-Algorithm: fixed_window
```

```json
{
  "success": false,
  "error_code": "RATE_LIMIT_EXCEEDED",
  "message": "Rate limit exceeded. Please try again later.",
  "marathi_message": "तुमची विनंती मर्यादा पूर्ण झाली आहे. कृपया थोड्या वेळाने पुन्हा प्रयत्न करा."
}
```

`Retry-After` is the number of seconds until a request will be allowed again, read from Redis on every call.

### Status codes

| Status | When | `error_code` |
|---|---|---|
| `200` | Request allowed | none |
| `401` | Missing or unknown API key | `INVALID_API_KEY` |
| `403` | User key on an admin endpoint | `ADMIN_ACCESS_DENIED` |
| `422` | Invalid config body | FastAPI validation error |
| `429` | Quota used up | `RATE_LIMIT_EXCEEDED` |
| `500` | Unexpected server error | `INTERNAL_SERVER_ERROR` |

## Two API instances sharing Redis

Because all state is in Redis, any number of API instances enforce a single shared limit per user.

Start two instances in separate terminals:

```bash
uvicorn app.main:app --port 8000
uvicorn app.main:app --port 8001
```

Give `user_101` 5 requests per minute, reset the counter, and alternate requests between the two instances:

```bash
curl -s -w "\n" -X POST http://127.0.0.1:8000/api/config \
  -H "X-API-Key: demo-admin-key" -H "Content-Type: application/json" \
  -d '{"user_id": "user_101", "limit": 5, "window_seconds": 60, "algorithm": "fixed_window"}'
curl -s -w "\n" -X POST http://127.0.0.1:8000/api/test/reset/user_101 -H "X-API-Key: demo-admin-key"

for i in 1 2 3 4 5 6; do
  port=$((8000 + i % 2))
  curl -s -o /dev/null -w "request $i via :$port -> %{http_code}\n" \
    -H "X-API-Key: demo-user-101-key" "http://127.0.0.1:$port/api/data"
done
```

<details>
<summary>Windows PowerShell version</summary>

```powershell
$admin = @{ "X-API-Key" = "demo-admin-key" }
$body = '{"user_id": "user_101", "limit": 5, "window_seconds": 60, "algorithm": "fixed_window"}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/config -Headers $admin -ContentType "application/json" -Body $body
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/test/reset/user_101 -Headers $admin

1..6 | ForEach-Object {
    $port = 8000 + ($_ % 2)
    curl.exe -s -o NUL -w "request $_ via :$port -> %{http_code}`n" -H "X-API-Key: demo-user-101-key" "http://127.0.0.1:$port/api/data"
}
```

</details>

The loop prints:

```text
request 1 via :8001 -> 200
request 2 via :8000 -> 200
request 3 via :8001 -> 200
request 4 via :8000 -> 200
request 5 via :8001 -> 200
request 6 via :8000 -> 429
```

Port 8000 served only two of the five allowed requests, yet it rejects the 6th, because both instances share one counter. Restarting an instance mid-window doesn't reset it either. Splitting 100 concurrent requests across both instances with a quota of 10 gives exactly 10 × `200` and 90 × `429`.

## Dashboard

Open http://127.0.0.1:8000/dashboard, choose a user, limit, window, algorithm and number of requests, then click **Run Concurrency Test**. The page:

1. saves the config with the admin key,
2. resets the user's counters,
3. calls `/api/status` to confirm the right user and config,
4. fires all requests at once and shows the 200 vs 429 split and the total time.

## Running the tests

The tests use the Redis at `REDIS_URL` and overwrite the demo users' config and counters, so point them at a local or throwaway Redis.

```bash
pytest -v
```

| Requirement | Test file | What it checks |
|---|---|---|
| Normal requests and quota exceeded | `tests/test_rate_limit.py` | Limit 2: requests 1 and 2 return 200, request 3 returns 429 |
| Quota recovery | `tests/test_rate_limit_recovery.py` | Limit 2 per 2 s: blocked, then allowed again after 2.5 s |
| Multiple users | `tests/test_multiple_users.py` | `user_101` (limit 2) and `user_102` (limit 3) are counted independently |
| Concurrency | `tests/test_concurrency.py` | 100 simultaneous requests with quota 10: exactly 10 × 200 and 90 × 429 |
| Invalid authentication | `tests/test_auth.py` | Valid key gets 200, missing key gets 401, user key on `/api/config` gets 403 |
| Admin configuration | `tests/test_config.py` | Admin can update a config, an unknown algorithm gets 422 |

The `test_*.py` scripts in the project root are quick manual checks that call the algorithms directly, for example `python test_token_bucket.py`.

## Project structure

```text
.
├── app/
│   ├── main.py                        # App setup, exception handlers, /health, /dashboard
│   ├── dashboard.html                 # Concurrency test UI
│   ├── core/
│   │   ├── config.py                  # REDIS_URL, demo API keys, default limits
│   │   └── exceptions.py              # Custom exceptions
│   ├── database/redis_client.py       # Shared async Redis client
│   ├── services/
│   │   ├── auth.py                    # X-API-Key authentication and admin check
│   │   ├── rate_limiter.py            # Fixed Window and Token Bucket Lua scripts
│   │   └── rate_limit_config.py       # Per-user config stored in Redis
│   ├── controllers/                   # Endpoint logic
│   ├── routes/                        # API routers
│   ├── models/schemas.py              # Request validation (Pydantic)
│   └── handlers/exception_handler.py  # JSON error responses
├── tests/                             # pytest suite
├── test_*.py                          # Manual algorithm scripts
├── .env.example
├── pytest.ini
└── requirements.txt
```

## Security notes

This is a demo project. Before deploying it anywhere public:

- Replace the hardcoded demo keys in `app/core/config.py` with keys loaded from environment variables or a secret store.
- Remove or protect `/dashboard` (it pre-fills the demo admin key) and `/api/test/reset/{user_id}`.
- Keep Redis on a private network with a password or ACL.

## Roadmap

- Sliding Window Log as a third algorithm
- Live remaining quota in `/api/status`
- Redis-backed limit on simultaneous in-flight requests
- Analytics endpoint with allowed and blocked counts per user
- Benchmark comparing Fixed Window and Token Bucket

## Author

**Divyesh Potawde** · [GitHub](https://github.com/DivyeshPotawde)
