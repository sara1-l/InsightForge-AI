from collections import defaultdict, deque
from time import time
from typing import Callable

from fastapi import HTTPException, Request, status

from app.core.config import settings

_buckets: dict[str, deque[float]] = defaultdict(deque)


def _client_key(request: Request, scope: str) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    host = forwarded or (request.client.host if request.client else "unknown")
    return f"{scope}:{host}"


def rate_limit(scope: str, max_requests: int) -> Callable[[Request], None]:
    def dependency(request: Request) -> None:
        if settings.app_env != "production" or max_requests <= 0:
            return

        now = time()
        window_start = now - 60
        key = _client_key(request, scope)
        bucket = _buckets[key]

        while bucket and bucket[0] < window_start:
            bucket.popleft()

        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for {scope}. Please retry shortly.",
            )

        bucket.append(now)

    return dependency


auth_rate_limit = rate_limit("auth", settings.auth_rate_limit_per_minute)
upload_rate_limit = rate_limit("upload", settings.upload_rate_limit_per_minute)
