"""
Rate Limiter for AI Lead Generation Platform.

Implements token bucket rate limiting for API calls.
"""

import asyncio
import time
from collections import defaultdict
from dataclasses import dataclass, field

from src.config import settings
from src.utils.exceptions import RateLimitExceededError
from src.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class TokenBucket:
    """Token bucket for rate limiting."""
    
    capacity: int
    refill_rate: float  # tokens per second
    tokens: float = field(default=0.0)
    last_refill: float = field(default_factory=time.time)
    
    def __post_init__(self) -> None:
        """Initialize with full bucket."""
        self.tokens = float(self.capacity)
    
    def refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now
    
    def consume(self, tokens: int = 1) -> bool:
        """Try to consume tokens.
        
        Args:
            tokens: Number of tokens to consume
            
        Returns:
            True if tokens were available and consumed
        """
        self.refill()
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False
    
    @property
    def wait_time(self) -> float:
        """Time to wait for one token."""
        self.refill()
        if self.tokens >= 1:
            return 0.0
        return (1 - self.tokens) / self.refill_rate


class RateLimiter:
    """Rate limiter for external API calls.
    
    Implements per-service rate limiting using token buckets.
    """
    
    # Default rate limits per service (requests per minute)
    DEFAULT_LIMITS = {
        "openrouter": 60,
        "huggingface": 30,
        "search_api": 30,
        "enrichment_api": 20,
        "web_scraper": 30,
    }
    
    def __init__(self) -> None:
        """Initialize rate limiter with default limits."""
        self._buckets: dict[str, TokenBucket] = {}
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        
        # Initialize buckets for known services
        for service, rpm in self.DEFAULT_LIMITS.items():
            self._buckets[service] = TokenBucket(
                capacity=rpm,
                refill_rate=rpm / 60.0,  # Convert to per-second
            )
        
        # Apply configured global limit
        if settings.rate_limit_requests_per_minute:
            self._buckets["global"] = TokenBucket(
                capacity=settings.rate_limit_requests_per_minute,
                refill_rate=settings.rate_limit_requests_per_minute / 60.0,
            )
    
    async def acquire(
        self,
        service: str,
        *,
        tokens: int = 1,
        wait: bool = True,
        timeout: float = 60.0,
    ) -> bool:
        """Acquire rate limit tokens for a service.
        
        Args:
            service: Service name
            tokens: Number of tokens to acquire
            wait: If True, wait for tokens; if False, fail immediately
            timeout: Maximum time to wait for tokens
            
        Returns:
            True if tokens were acquired
            
        Raises:
            RateLimitExceededError: If rate limit exceeded and wait=False
        """
        async with self._locks[service]:
            # Check global limit first
            if "global" in self._buckets:
                global_bucket = self._buckets["global"]
                if not await self._try_acquire(global_bucket, tokens, wait, timeout):
                    raise RateLimitExceededError(
                        f"Global rate limit exceeded",
                        service="global",
                        limit=settings.rate_limit_requests_per_minute,
                        window_seconds=60,
                        retry_after=int(global_bucket.wait_time) + 1,
                    )
            
            # Check service-specific limit
            if service not in self._buckets:
                # Unknown service - create a default bucket
                self._buckets[service] = TokenBucket(
                    capacity=30,
                    refill_rate=30 / 60.0,
                )
            
            bucket = self._buckets[service]
            if not await self._try_acquire(bucket, tokens, wait, timeout):
                raise RateLimitExceededError(
                    f"Rate limit exceeded for {service}",
                    service=service,
                    limit=int(bucket.capacity),
                    window_seconds=60,
                    retry_after=int(bucket.wait_time) + 1,
                )
            
            logger.debug(
                "rate_limit_acquired",
                service=service,
                tokens=tokens,
                remaining=bucket.tokens,
            )
            return True
    
    async def _try_acquire(
        self,
        bucket: TokenBucket,
        tokens: int,
        wait: bool,
        timeout: float,
    ) -> bool:
        """Try to acquire tokens from a bucket.
        
        Args:
            bucket: Token bucket
            tokens: Tokens to acquire
            wait: Whether to wait
            timeout: Maximum wait time
            
        Returns:
            True if acquired
        """
        if bucket.consume(tokens):
            return True
        
        if not wait:
            return False
        
        # Wait for tokens
        start = time.time()
        while time.time() - start < timeout:
            wait_time = min(bucket.wait_time, timeout - (time.time() - start))
            if wait_time <= 0:
                break
            await asyncio.sleep(wait_time)
            if bucket.consume(tokens):
                return True
        
        return False
    
    def get_remaining(self, service: str) -> int:
        """Get remaining requests for a service.
        
        Args:
            service: Service name
            
        Returns:
            Remaining requests
        """
        if service not in self._buckets:
            return 0
        bucket = self._buckets[service]
        bucket.refill()
        return int(bucket.tokens)
    
    def get_limits(self) -> dict[str, dict]:
        """Get all rate limit statuses.
        
        Returns:
            Dictionary of service -> status
        """
        result = {}
        for service, bucket in self._buckets.items():
            bucket.refill()
            result[service] = {
                "capacity": bucket.capacity,
                "remaining": int(bucket.tokens),
                "refill_rate_per_minute": int(bucket.refill_rate * 60),
            }
        return result


# Singleton instance
_rate_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    """Get the rate limiter singleton."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter
