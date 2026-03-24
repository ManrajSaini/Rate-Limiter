import asyncio
import httpx
import time

BASE_URL = "http://localhost:8000"

SCENARIOS = [
    {"name": "free tier (/api/data)", "url": f"{BASE_URL}/api/data", "expected_limit": 10},
    {"name": "pro tier (/api/export)", "url": f"{BASE_URL}/api/export", "expected_limit": 100},
    {"name": "admin tier (/api/admin)", "url": f"{BASE_URL}/api/admin", "expected_limit": 1000},
]

async def fire_request(client: httpx.AsyncClient, url: str, results: dict):
    try:
        r = await client.get(url)
        if r.status_code == 200:
            results['allowed'] += 1
        elif r.status_code == 429:
            results['rejected'] += 1
        else:
            results['errors'] += 1
    except Exception as e:
        results["errors"] += 1
        print(f"Request failed: {type(e).__name__}: {e}")

async def run_scenario(name: str, url: str, expected_limit: int, total: int, concurrency: int):
    results = {"allowed": 0, "rejected": 0, "errors": 0}

    print(f"\n{'-'*40}")
    print(f"{name}")
    print(f"{total} requests | concurrency={concurrency} | expected_limit={expected_limit}")
    print(f"\n{'-'*40}")

    start = time.perf_counter()

    async with httpx.AsyncClient() as client:
        for batch_start in range(0, total, concurrency):
            batch = [
                fire_request(client, url, results)
                for _ in range(min(concurrency, total-batch_start))
            ]
            await asyncio.gather(*batch)

    elapsed = time.perf_counter() - start

    rejection_rate = results['rejected']/total*100
    allowed = results['allowed']
    limit_held = allowed <= expected_limit * 1.05
    # allow 5% tolerance for high concurrency boundary effects

    print(f"Total requests : {total}")
    print(f"Allowed : {allowed} {'✅' if limit_held else '❌ limit violated'}")
    print(f"Rejected : {results['rejected']} ({rejection_rate:.1f})")
    print(f"Errors : {results['errors']}")
    print(f"Time elapsed : {elapsed:.2f}s")
    print(f"Throughput : {total/elapsed:.0f} req/s")

    return limit_held

async def run_refill_test():
    print(f"\n{'-'*40}")
    print("Refill test (/api/data, free tier)")
    print(f"Exhaust -> wait 3s -> verify refill")
    print(f"\n{'-'*40}")

    async with httpx.AsyncClient() as client:
        # exhaust the bucket
        results = {"allowed": 0, "rejected": 0, "errors": 0}
        burst = [fire_request(client, f"{BASE_URL}/api/data", results) for _ in range(15)]
        await asyncio.gather(*burst)
        print(f"After burst -> allowed={results['allowed']} rejected={results['rejected']}")

        # wait for refill
        print(f"waiting 3 seconds")
        await asyncio.sleep(3)

        # should allow again
        r = await client.get(f"{BASE_URL}/api/data")
        status = "Allowed" if r.status_code == 200 else "Rejected"
        remaining = r.headers.get("x-ratelimit-remaining", "N/A")
        print(f"After wait -> {status} | remaining={remaining}")


async def main():
    print("\nRate limiter load test")
    print(f"Target: {BASE_URL}")

    all_passed = True

    # burst test for each tier
    for scenario in SCENARIOS:
        passed = await run_scenario(
            name = scenario["name"],
            url = scenario["url"],
            expected_limit = scenario["expected_limit"],
            total = min(scenario["expected_limit"]*3, 150),
            concurrency = 20
        )
        all_passed = all_passed and passed
        await asyncio.sleep(3)

    await run_refill_test()

    print(f"\n{'-'*40}")
    print(f"{'all limits held' if all_passed else 'some limits violated'}")
    print(f"\n{'-'*40}")

if __name__ == "__main__":
    asyncio.run(main())