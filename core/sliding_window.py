from collections import deque
from threading import Lock
import time

class SlidingWindowLog:
    def __init__(self, window_size: int, limit: int):
        self.window_size = window_size  # seconds
        self.limit = limit  # max requests allowed in window
        self.log = deque()
        self.lock = Lock()

    def allow_request(self) -> bool:
        with self.lock:
            current_time = time.time()
            window_start = current_time - self.window_size
            while self.log and self.log[0] < window_start:
                self.log.popleft()
            
            if len(self.log) < self.limit:
                self.log.append(current_time)
                return True
            return False
            