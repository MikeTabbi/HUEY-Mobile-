"""
Redis connection pool for JWT blocklist, caching, and pub/sub.
"""

import redis.asyncio as redis

from app.config import settings

# Connection pool — shared across the application
redis_pool = redis.ConnectionPool.from_url(
    settings.redis_url,
    decode_responses=True,
    max_connections=50,
)


async def get_redis() -> redis.Redis:
    """
    FastAPI dependency that provides a Redis client.
    Usage: cache: redis.Redis = Depends(get_redis)
    """
    return redis.Redis(connection_pool=redis_pool)
