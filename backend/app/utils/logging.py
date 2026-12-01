# ANCHOR: utils.logging
# PURPOSE: Structured logging configuration
# Dependencies: structlog
# CRITICAL: Mask sensitive data in logs
# DO: Include request context in all logs
# DONT: Log PII, passwords, or tokens

import logging
import sys
from typing import Any

import structlog

from app.core.config import get_settings

settings = get_settings()


def add_app_context(logger: logging.Logger, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    event_dict["app"] = "ai-corporate-docs-agent"
    event_dict["environment"] = "development" if settings.debug else "production"
    return event_dict


def configure_logging() -> None:
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.DEBUG if settings.debug else logging.INFO,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            add_app_context,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    return structlog.get_logger(name)