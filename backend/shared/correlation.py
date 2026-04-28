"""Per-invocation correlation ID management and logger factory."""
from __future__ import annotations

import logging
import uuid

_correlation_id: str = ""


def init_correlation(event: dict) -> str:
    """Extract correlation ID from API Gateway headers or generate a new one."""
    global _correlation_id
    headers = event.get("headers") or {}
    cid = (
        headers.get("x-correlation-id")
        or headers.get("X-Correlation-ID")
        or str(uuid.uuid4())
    )
    _correlation_id = cid
    return cid


def get_correlation_id() -> str:
    global _correlation_id
    if not _correlation_id:
        _correlation_id = str(uuid.uuid4())
    return _correlation_id


class _CorrelationFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = get_correlation_id()
        return True


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        fmt = logging.Formatter(
            "[%(levelname)s] [%(correlation_id)s] %(name)s: %(message)s"
        )
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    logger.addFilter(_CorrelationFilter())
    logger.setLevel(logging.INFO)
    return logger
