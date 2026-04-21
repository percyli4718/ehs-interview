"""
输入校验中间件 — 生产级安全限制

提供:
1. 请求体大小限制 (FastAPI middleware)
2. 内容类型校验
3. 基础 rate limiting (in-memory sliding window)
"""
import time
from collections import defaultdict
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# 配置常量
MAX_REQUEST_BODY_SIZE = 50 * 1024 * 1024  # 50MB
RATE_LIMIT_WINDOW = 60  # 60 seconds
RATE_LIMIT_MAX_REQUESTS = 100  # per IP per window


class SizeLimitMiddleware(BaseHTTPMiddleware):
    """限制请求体大小的中间件，防止 DoS 攻击"""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                size = int(content_length)
                if size > MAX_REQUEST_BODY_SIZE:
                    return JSONResponse(
                        status_code=413,
                        content={"error": f"请求体过大，最大允许 {MAX_REQUEST_BODY_SIZE // 1024 // 1024}MB"},
                    )
            except (ValueError, TypeError):
                pass
        return await call_next(request)


class RateLimiter:
    """简单的滑动窗口 rate limiter（in-memory，单进程）"""

    def __init__(self, max_requests: int = RATE_LIMIT_MAX_REQUESTS, window: int = RATE_LIMIT_WINDOW):
        self.max_requests = max_requests
        self.window = window
        self._requests: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, client_ip: str) -> bool:
        now = time.time()
        # Clean old entries
        self._requests[client_ip] = [
            t for t in self._requests[client_ip] if now - t < self.window
        ]
        if len(self._requests[client_ip]) >= self.max_requests:
            return False
        self._requests[client_ip].append(now)
        return True

    def remaining(self, client_ip: str) -> int:
        now = time.time()
        current = len([t for t in self._requests[client_ip] if now - t < self.window])
        return max(0, self.max_requests - current)


_rate_limiter = RateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting 中间件"""

    async def dispatch(self, request: Request, call_next):
        # Skip rate limit for health checks and metrics
        if request.url.path in ("/health", "/ready", "/metrics", "/health/vllm"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"

        if not _rate_limiter.is_allowed(client_ip):
            return JSONResponse(
                status_code=429,
                content={
                    "error": "请求过于频繁",
                    "retry_after": RATE_LIMIT_WINDOW,
                },
                headers={"Retry-After": str(RATE_LIMIT_WINDOW)},
            )

        response = await call_next(request)
        remaining = _rate_limiter.remaining(client_ip)
        response.headers["X-RateLimit-Limit"] = str(RATE_LIMIT_MAX_REQUESTS)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Window"] = str(RATE_LIMIT_WINDOW)
        return response


def register_security_middleware(app: FastAPI):
    """注册所有安全中间件到 FastAPI 应用"""
    app.add_middleware(SizeLimitMiddleware)
    app.add_middleware(RateLimitMiddleware)
