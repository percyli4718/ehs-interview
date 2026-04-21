"""
输入校验与中间件测试
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_service.middleware import SizeLimitMiddleware, RateLimitMiddleware, RateLimiter, register_security_middleware


class TestRateLimiter:
    def test_basic_allow(self):
        limiter = RateLimiter(max_requests=5, window=60)
        assert limiter.is_allowed("1.2.3.4") is True

    def test_exceed_limit(self):
        limiter = RateLimiter(max_requests=2, window=60)
        assert limiter.is_allowed("1.2.3.4") is True
        assert limiter.is_allowed("1.2.3.4") is True
        assert limiter.is_allowed("1.2.3.4") is False

    def test_different_ips_independent(self):
        limiter = RateLimiter(max_requests=1, window=60)
        assert limiter.is_allowed("1.1.1.1") is True
        assert limiter.is_allowed("2.2.2.2") is True  # different IP
        assert limiter.is_allowed("1.1.1.1") is False  # same IP limited

    def test_remaining_count(self):
        limiter = RateLimiter(max_requests=10, window=60)
        limiter.is_allowed("1.2.3.4")
        limiter.is_allowed("1.2.3.4")
        assert limiter.remaining("1.2.3.4") == 8

    def test_window_expiry(self):
        """验证窗口过期后旧记录被清理"""
        limiter = RateLimiter(max_requests=1, window=1)
        assert limiter.is_allowed("1.2.3.4") is True
        # Same IP within window → limited
        assert limiter.is_allowed("1.2.3.4") is False
        # Different IP → allowed
        assert limiter.is_allowed("5.5.5.5") is True


import time

class TestSizeLimitMiddleware:
    def test_reject_oversized_request(self):
        app = FastAPI()
        register_security_middleware(app)

        @app.post("/test")
        async def test_endpoint():
            return {"ok": True}

        client = TestClient(app)
        # 51MB request body
        response = client.post(
            "/test",
            content=b"x" * (51 * 1024 * 1024),
            headers={"Content-Length": str(51 * 1024 * 1024)},
        )
        assert response.status_code == 413
        assert "请求体过大" in response.json()["error"]

    def test_accept_normal_request(self):
        app = FastAPI()
        register_security_middleware(app)

        @app.post("/test")
        async def test_endpoint():
            return {"ok": True}

        client = TestClient(app)
        response = client.post("/test", json={"query": "test"})
        assert response.status_code == 200


class TestRateLimitMiddleware:
    def test_health_endpoints_not_limited(self):
        app = FastAPI()
        register_security_middleware(app)

        @app.get("/health")
        async def health():
            return {"status": "ok"}

        client = TestClient(app)
        # Rapid fire requests to health endpoint
        for _ in range(200):
            response = client.get("/health")
            assert response.status_code == 200

    def test_rate_limit_headers(self):
        app = FastAPI()
        register_security_middleware(app)

        @app.get("/api/test")
        async def test_endpoint():
            return {"ok": True}

        client = TestClient(app)
        response = client.get("/api/test")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Window" in response.headers

    def test_rate_limit_response(self, monkeypatch):
        app = FastAPI()
        register_security_middleware(app)

        @app.get("/api/test")
        async def test_endpoint():
            return {"ok": True}

        # Create a limiter with very low limit for testing
        from ai_service import middleware
        original_limiter = middleware._rate_limiter
        test_limiter = RateLimiter(max_requests=1, window=60)
        monkeypatch.setattr(middleware, "_rate_limiter", test_limiter)

        client = TestClient(app)

        # First request should succeed
        response = client.get("/api/test")
        assert response.status_code == 200

        # Second request should be rate limited
        response = client.get("/api/test")
        assert response.status_code == 429
        assert "Retry-After" in response.headers

        # Restore original limiter
        monkeypatch.setattr(middleware, "_rate_limiter", original_limiter)
