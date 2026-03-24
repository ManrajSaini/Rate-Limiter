import unittest
from unittest.mock import patch
import time
from threading import Thread, Barrier
from core.sliding_window import SlidingWindowLog

class TestSlidingWindowLog(unittest.TestCase):
    def test_under_limit(self):
        log = SlidingWindowLog(window_size=10, limit=5)
        for _ in range(4):
            self.assertTrue(log.allow_request())

    def test_above_limit(self):
        log = SlidingWindowLog(window_size=10, limit=5)
        for _ in range(5):
            log.allow_request()
        self.assertFalse(log.allow_request())

    def test_allow_after_window_slide(self):
        log = SlidingWindowLog(window_size=2, limit=5)
        for _ in range(5):
            self.assertTrue(log.allow_request())

        self.assertFalse(log.allow_request())
        time.sleep(2.1)
        self.assertTrue(log.allow_request())

    def test_boundary_limit_exploit(self):
        with patch('core.sliding_window.time') as mock_time:
            mock_time.time.return_value = 0.0
            log = SlidingWindowLog(window_size=60, limit=5)
            for _ in range(5):
                log.allow_request()

            mock_time.time.return_value = 59.0
            self.assertFalse(log.allow_request())

            mock_time.time.return_value = 61.0
            self.assertTrue(log.allow_request())

    def test_race_condition(self):
        log = SlidingWindowLog(window_size=10, limit=1)
        results = []
        barrier = Barrier(50)

        def task():
            barrier.wait()
            result = log.allow_request()
            results.append(result)

        threads = [Thread(target=task) for _ in range(50)]

        for t in threads: t.start()
        for t in threads: t.join()

        self.assertEqual(results.count(True), 1)