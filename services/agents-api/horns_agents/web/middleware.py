"""Middleware for API authentication and rate limiting."""

import os
import secrets
from typing import Callable
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse


# === API Key Authentication ===

def get_api_key() -> str:
    """Get API key from environment."""
    api_key = os.getenv("HORNS_API_KEY", "")
    if not api_key or api_key.startswith("generate-"):
        # For development, allow any key if not configured
        if os.getenv("AUTH_MODE") == "dev-bypass":
            return ""
    return api_key


async def require_api_key(request: Request) -> None:
    """
    Dependency to require API key authentication.

    Raises:
        HTTPException: 401 if API key is missing or invalid
    """
    expected_key = get_api_key()

    # Skip auth in dev-bypass mode
    if os.getenv("AUTH_MODE") == "dev-bypass":
        return

    # If no key configured, allow (for initial setup)
    if not expected_key:
        return

    # Check for API key in header
    provided_key = request.headers.get("X-API-Key", "")

    if not provided_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    # Timing-safe comparison
    if not secrets.compare_digest(provided_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )


# === Rate Limiting (Simple In-Memory) ===

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict

# Simple in-memory rate limiter
_rate_limit_storage: Dict[str, list] = defaultdict(list)
_RATE_LIMIT_REQUESTS = 10  # requests
_RATE_LIMIT_WINDOW = 60  # seconds


def check_rate_limit(client_ip: str) -> bool:
    """
    Check if client has exceeded rate limit.

    Args:
        client_ip: Client IP address

    Returns:
        True if within limit, False if exceeded
    """
    now = datetime.now()
    cutoff = now - timedelta(seconds=_RATE_LIMIT_WINDOW)

    # Clean old requests
    _rate_limit_storage[client_ip] = [
        ts for ts in _rate_limit_storage[client_ip]
        if ts > cutoff
    ]

    # Check limit
    if len(_rate_limit_storage[client_ip]) >= _RATE_LIMIT_REQUESTS:
        return False

    # Add current request
    _rate_limit_storage[client_ip].append(now)
    return True


async def rate_limit_middleware(request: Request, call_next: Callable):
    """
    Middleware to enforce rate limiting on scan creation.

    Only applies to POST /api/v1/scans
    """
    # Only rate limit scan creation
    if request.method == "POST" and request.url.path == "/api/v1/scans":
        client_ip = request.client.host if request.client else "unknown"

        if not check_rate_limit(client_ip):
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "detail": f"Maximum {_RATE_LIMIT_REQUESTS} scan requests per {_RATE_LIMIT_WINDOW} seconds",
                },
            )

    response = await call_next(request)
    return response
