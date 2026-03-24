from fastapi import Depends, FastAPI, Request, Response, HTTPException
import logging, json, time
from core.config import RateLimitRegistry, TIER_CONFIGS

app = FastAPI()
registry = RateLimitRegistry()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------- route dependency
def make_rate_limiter(tier: str):
    if tier not in TIER_CONFIGS:
        raise ValueError(f"Unknown tier: {tier}")
    
    def dependency(request: Request, response: Response):
        try:
            user_id = request.client.host
            bucket = registry.get_bucket(user_id, tier)

            if not bucket.allow_request():
                logger.warning(json.dumps({
                    "event": "rate_limit_exceeded",
                    "user_id": user_id,
                    "endpoint": request.url.path,
                    "timestamp": time.time(),
                    "limit": bucket.capacity,
                    "tier": tier
                }))
                raise HTTPException(
                    status_code=429, 
                    detail="Rate limit exceeded",
                    headers={
                        "X-RateLimit-Limit": str(bucket.capacity),
                        "X-RateLimit-Remaining": "0",
                        "Retry-After": "1"
                    }
                )
            
            response.headers["X-RateLimit-Limit"] = str(bucket.capacity)
            response.headers["X-RateLimit-Remaining"] = str(bucket.remaining_tokens())
            response.headers["X-RateLimit-Tier"] = tier

        except HTTPException:
            raise   # re-raise 429 otherwise it will swallow them as generic errors

        except Exception as e:
            logger.error(json.dumps({
                "event": "rate_limit_error",
                "error": str(e),
                "user_id": request.client.host
            }))
        
    return dependency

# ----------------------- routes
@app.get("/api/data")
def get_data(limited = Depends(make_rate_limiter("free"))):
    return {"data": "This is your data"}

@app.get("/api/export")
def get_data(limited = Depends(make_rate_limiter("pro"))):
    return {"data": "This is your data"}

@app.get("/api/admin")
def get_data(limited = Depends(make_rate_limiter("admin"))):
    return {"data": "This is your data"}