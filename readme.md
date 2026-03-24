# Rate Limiter — Pure Python 

A production-grade rate limiter built from scratch in Python, implementing multiple algorithms and serving real HTTP traffic via FastAPI.

Built as a focused engineering exercise covering concurrency, data structures, HTTP design, and distributed systems thinking.

---

## What's Inside

### Algorithms Implemented

**Token Bucket** (`core/token_bucket.py`)
- Allows controlled bursts up to a capacity limit
- Tokens refill at a fixed rate over time using lazy evaluation (no background threads)
- Thread-safe via `threading.Lock`
- O(1) memory per user

**Sliding Window Log** (`core/sliding_window.py`)
- Tracks exact timestamps of every request in a rolling time window
- Uses `collections.deque` for O(1) append and eviction
- Prevents boundary exploits that fixed-window counters are vulnerable to
- Thread-safe via `threading.Lock`
- O(n) memory per user where n = requests in window

### HTTP Layer (`api/app.py`)
- FastAPI application with per-tier rate limiting via dependency injection
- Per-user isolation — each IP gets its own bucket
- Factory pattern (`make_rate_limiter(tier)`) for per-route limit configuration
- Proper HTTP 429 responses with standard headers
- Graceful degradation — rate limiter failure never takes down the API
- Structured JSON logging on every rejection

### Rate Limit Tiers (`core/config.py`)
| Tier  | Capacity | Refill Rate |
|-------|----------|-------------|
| free  | 10 req   | 1 req/s     |
| pro   | 100 req  | 10 req/s    |
| admin | 1000 req | 100 req/s   |

<img width="433" height="877" alt="image" src="https://github.com/user-attachments/assets/774bf668-26c2-4384-afbe-5522c6515b45" />

<img width="593" height="195" alt="image" src="https://github.com/user-attachments/assets/49a87455-8a22-4d28-b1f3-d5338e5a4a55" />



### Response Headers
Every response includes standard rate limit headers:
```
X-RateLimit-Limit      → configured limit for this tier
X-RateLimit-Remaining  → tokens left in current window
X-RateLimit-Tier       → tier name (free / pro / admin)
Retry-After            → seconds until next token available (on 429 only)
```

---

## Getting Started

### Install dependencies
```bash
pip install -r requirements.txt
```

### Run the API
```bash
uvicorn api.app:app --reload
```

### Run unit tests
```bash
python -m pytest tests/
```

### Run load test (server must be running)
```bash
python -m tests.load_test
```

---

## API Endpoints

| Endpoint     | Tier  | Limit       |
|--------------|-------|-------------|
| GET /api/data   | free  | 10 req/min  |
| GET /api/export | pro   | 100 req/min |
| GET /api/admin  | admin | 1000 req/min|

---

## Key Engineering Decisions

**Why Token Bucket over Sliding Window for the API layer?**
Token bucket uses O(1) memory per user regardless of traffic volume. At scale (millions of users), storing every request timestamp becomes a serious infrastructure cost. Token bucket is what Stripe, AWS API Gateway, and most general-purpose APIs use in production.

**Why a RateLimiterRegistry class over module-level globals?**
Encapsulates the dict and lock together. More importantly, each test can instantiate a fresh registry — no state bleeding between tests, which is a common source of flaky test suites.

**Why fail open on rate limiter errors?**
Failing closed during a rate limiter outage takes down the entire API for all users. Temporarily allowing excess requests during a limiter failure is a better trade-off than complete downtime. Every rejection and every error is logged as structured JSON for observability.

**Why `asyncio.sleep` and not `time.sleep` in the load test?**
`time.sleep` blocks the entire event loop — every other coroutine freezes for the duration. `asyncio.sleep` yields control back to the event loop, allowing other coroutines to continue running. Always use `asyncio.sleep` inside async functions.

---

## Concepts Covered

- Token bucket and sliding window rate limiting algorithms
- Thread safety with `threading.Lock` and `threading.Barrier`
- Race condition detection and prevention
- Lazy evaluation for time-based state (virtual clock refill)
- FastAPI dependency injection pattern
- HTTP rate limit headers (RFC 6585)
- Closure and factory function pattern in Python
- Structured JSON logging for observability
- Async I/O with `asyncio` and `httpx`
- Graceful degradation and fail-open design
- Distributed rate limiting theory (Redis + Lua atomicity)

---

## Requirements

```
fastapi
uvicorn
httpx
pytest
```
