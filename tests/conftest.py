"""Shared pytest fixtures."""

import pytest

from app.database.redis_client import redis_client


@pytest.fixture(autouse=True)
def fresh_redis_pool():
    """Start every test with an empty Redis connection pool.

    The app shares one module-level async Redis client. pytest-asyncio and
    FastAPI's TestClient run each test on a new event loop, so a pooled
    connection opened by an earlier test belongs to a loop that is already
    closed. Reusing it fails with "RuntimeError: Event loop is closed" when
    the whole suite runs in one process. reset() drops those stale
    connections so each test opens its own.
    """
    redis_client.connection_pool.reset()
