from collections.abc import AsyncGenerator

import redis.asyncio as aioredis

from src.config.settings import settings

_pool: aioredis.ConnectionPool | None = None


def _get_pool() -> aioredis.ConnectionPool:
    global _pool
    if _pool is None:
        _pool = aioredis.ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=20,
            decode_responses=True,
        )
    return _pool


async def get_redis() -> AsyncGenerator[aioredis.Redis, None]:
    """FastAPI dependency that yields a Redis client."""
    client: aioredis.Redis = aioredis.Redis(connection_pool=_get_pool())
    try:
        yield client
    finally:
        await client.aclose()


class RedisCache:
    """Thin wrapper for cache get/set/delete with a namespace prefix."""

    def __init__(self, redis: aioredis.Redis, namespace: str = "cache") -> None:
        self._r = redis
        self._ns = namespace

    def _k(self, key: str) -> str:
        return f"{self._ns}:{key}"

    async def get(self, key: str) -> str | None:
        return await self._r.get(self._k(key))

    async def set(self, key: str, value: str, ttl: int = settings.REDIS_CACHE_TTL) -> None:
        await self._r.setex(self._k(key), ttl, value)

    async def delete(self, key: str) -> None:
        await self._r.delete(self._k(key))

    async def bust_prefix(self, prefix: str) -> None:
        """Delete every key matching namespace:prefix:*"""
        async for key in self._r.scan_iter(f"{self._ns}:{prefix}:*"):
            await self._r.delete(key)
