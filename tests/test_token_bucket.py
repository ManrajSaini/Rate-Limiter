import unittest
import time
from threading import Thread, Barrier
from core.token_bucket import TokenBucket

class TestTokenBucket(unittest.TestCase):
    def test_allow_request(self):
        bucket = TokenBucket(capacity=5, refill_rate=1)
        allowed_requests = 0
        for _ in range(5):
            if bucket.allow_request():
                allowed_requests += 1

        self.assertEqual(allowed_requests, 5)

    def test_reject_on_empty_bucket(self):
        bucket = TokenBucket(capacity=2, refill_rate=2)
        bucket.allow_request()
        bucket.allow_request()
        self.assertFalse(bucket.allow_request())
        time.sleep(1.1)
        self.assertTrue(bucket.allow_request())

    def test_bucket_overflow(self):
        bucket = TokenBucket(capacity=5, refill_rate=10)
        time.sleep(2)

        for _ in range(5):
            self.assertTrue(bucket.allow_request())
        self.assertFalse(bucket.allow_request())

    def test_race_condition(self):
        bucket = TokenBucket(capacity=1, refill_rate=0)
        results = []
        barrier = Barrier(50)

        def task():
            barrier.wait()
            result = bucket.allow_request()
            results.append(result)

        threads = [Thread(target=task) for _ in range(50)]

        for t in threads: t.start()
        for t in threads: t.join()

        self.assertEqual(results.count(True), 1)

        