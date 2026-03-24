from threading import Lock
import time

class TokenBucket:
    def __init__(self, capacity: int, refill_rate: float):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.current_tokens = float(capacity)   # starts full
        self.last_refill_time = time.time()     # now
        self.lock = Lock()

    def allow_request(self) -> bool:
        with self.lock:
            current_time = time.time()
            elapsed_time = current_time - self.last_refill_time
            tokens_to_add = elapsed_time * self.refill_rate
            self.current_tokens = min(self.capacity, self.current_tokens + tokens_to_add)
            self.last_refill_time = current_time

            if self.current_tokens >= 1:
                self.current_tokens -= 1
                return True
            return False

    def remaining_tokens(self) -> int:
        with self.lock:
            return int(self.current_tokens)