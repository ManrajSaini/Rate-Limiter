from dataclasses import dataclass
from core.token_bucket import TokenBucket
from threading import Lock

@dataclass
class RateLimitConfig:
    capacity: int
    refill_rate: float
    tier: str
    # free, pro or admin

TIER_CONFIGS = {
    "free": RateLimitConfig(capacity=10, refill_rate=1, tier="free"),
    "pro": RateLimitConfig(capacity=100, refill_rate=10, tier="pro"),
    "admin": RateLimitConfig(capacity=1000, refill_rate=100, tier="admin")
}

class RateLimitRegistry:
    def __init__(self):
        self.buckets: dict[str, TokenBucket] = {}
        self.lock = Lock()

    def get_bucket(self, user_id, tier: str) -> TokenBucket:
        key = f"{tier}:{user_id}"
        with self.lock:
            if key not in self.buckets:
                config = TIER_CONFIGS[tier]
                self.buckets[key] = TokenBucket(capacity=config.capacity, refill_rate=config.refill_rate)
            return self.buckets[key]