from __future__ import annotations

import logging
import time
import uuid

logger = logging.getLogger("src.requests")


class RequestAuditMiddleware:
    """Añade un identificador de correlación y cabeceras defensivas básicas."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.correlation_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        started = time.monotonic()
        response = self.get_response(request)
        response.headers.setdefault("X-Request-ID", request.correlation_id)
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if response.get("Content-Type", "").startswith("text/html"):
            response.headers.setdefault("Cache-Control", "no-store")
        duration_ms = int((time.monotonic() - started) * 1000)
        logger.info(
            "%s %s -> %s en %sms",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
        )
        return response
