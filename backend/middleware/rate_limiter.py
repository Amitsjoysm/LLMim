"""Rate Limiting Middleware"""

from fastapi import Request, HTTPException, status
from datetime import datetime, timedelta
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)

class RateLimiter:
    """In-memory rate limiter (Redis-ready architecture)"""
    
    def __init__(self):
        # Store: {key: [(timestamp, count), ...]}
        self._store: Dict[str, list] = {}
        
        # Rate limits per subscription tier (requests per minute)
        self.tier_limits = {
            "free": 20,
            "starter": 60,
            "growth": 120,
            "pro": 300,
            "enterprise": 1000,
            "admin": 10000,
            "superadmin": 100000
        }
    
    def _clean_old_requests(self, key: str, window_seconds: int = 60):
        """Remove requests older than the time window"""
        if key not in self._store:
            return
        
        cutoff_time = datetime.now() - timedelta(seconds=window_seconds)
        self._store[key] = [
            (timestamp, count) for timestamp, count in self._store[key]
            if timestamp > cutoff_time
        ]
    
    def _get_request_count(self, key: str, window_seconds: int = 60) -> int:
        """Get total request count within time window"""
        self._clean_old_requests(key, window_seconds)
        
        if key not in self._store:
            return 0
        
        return sum(count for _, count in self._store[key])
    
    def _increment_request(self, key: str):
        """Increment request count"""
        now = datetime.now()
        
        if key not in self._store:
            self._store[key] = []
        
        self._store[key].append((now, 1))
    
    async def check_rate_limit(
        self,
        user_id: str,
        subscription_tier: str = "free",
        endpoint: Optional[str] = None
    ) -> bool:
        """Check if request is within rate limit"""
        
        # Get rate limit for tier
        limit = self.tier_limits.get(subscription_tier, self.tier_limits["free"])
        
        # Create rate limit key
        key = f"rate_limit:{user_id}"
        if endpoint:
            key = f"{key}:{endpoint}"
        
        # Check current count
        current_count = self._get_request_count(key)
        
        if current_count >= limit:
            logger.warning(f"Rate limit exceeded for user {user_id} ({subscription_tier}): {current_count}/{limit}")
            return False
        
        # Increment counter
        self._increment_request(key)
        return True
    
    async def get_rate_limit_info(
        self,
        user_id: str,
        subscription_tier: str = "free"
    ) -> Dict[str, int]:
        """Get rate limit information for user"""
        key = f"rate_limit:{user_id}"
        limit = self.tier_limits.get(subscription_tier, self.tier_limits["free"])
        current = self._get_request_count(key)
        
        return {
            "limit": limit,
            "remaining": max(0, limit - current),
            "used": current,
            "reset_in_seconds": 60
        }

# Global rate limiter instance
rate_limiter = RateLimiter()


async def rate_limit_dependency(request: Request):
    """FastAPI dependency for rate limiting"""
    # Get user from request state (set by auth middleware)
    user = getattr(request.state, "user", None)
    
    if not user:
        # If no user, apply strictest limit
        if not await rate_limiter.check_rate_limit("anonymous", "free"):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
                headers={"Retry-After": "60"}
            )
        return
    
    # Check rate limit for authenticated user
    if not await rate_limiter.check_rate_limit(user.id, user.subscription_tier):
        rate_info = await rate_limiter.get_rate_limit_info(user.id, user.subscription_tier)
        
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Limit: {rate_info['limit']}/minute. Upgrade your plan for higher limits.",
            headers={
                "Retry-After": "60",
                "X-RateLimit-Limit": str(rate_info['limit']),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": "60"
            }
        )
