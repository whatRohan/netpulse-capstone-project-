import logging
import logging.config
import re
import sys
from typing import Any

import structlog
from structlog.processors import JSONRenderer, TimeStamper
from structlog.stdlib import BoundLogger, LoggerFactory, ProcessorFormatter

_configured = False
_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}


def safe_device_id(value: str) -> str:
    return value if _SAFE_ID.fullmatch(value) else "[invalid]"


def redact_sensitive_fields(_: Any, __: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    for key in tuple(event_dict):
        if key.lower() in _SENSITIVE_FIELDS:
            event_dict[key] = "***"
    return event_dict


def _shared_processors() -> list[Any]:
    return [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        TimeStamper(fmt="iso", utc=True, key="timestamp"),
        redact_sensitive_fields,
    ]


def configure_logging() -> None:
    global _configured
    if _configured:
        return

    processors = _shared_processors()
    formatter = ProcessorFormatter(
        processor=JSONRenderer(),
        foreign_pre_chain=processors,
    )
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {"netpulse_json": {"()": lambda: formatter}},
            "handlers": {
                "netpulse_console": {
                    "class": "logging.StreamHandler",
                    "stream": sys.__stdout__,
                    "formatter": "netpulse_json",
                }
            },
            "loggers": {
                "netpulse": {
                    "handlers": ["netpulse_console"],
                    "level": "INFO",
                    "propagate": False,
                }
            },
        }
    )
    structlog.configure(
        processors=[*processors, ProcessorFormatter.wrap_for_formatter],
        logger_factory=LoggerFactory(),
        wrapper_class=BoundLogger,
        cache_logger_on_first_use=True,
    )
    _configured = True


def get_logger(name: str = "netpulse") -> BoundLogger:
    logger_name = "netpulse" if name == "netpulse" else f"netpulse.{name.rsplit('.', 1)[-1]}"
    return structlog.get_logger(logger_name)
