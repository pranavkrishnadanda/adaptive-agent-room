from __future__ import annotations

import logging
import os
import sys


LOGGER_NAME = "dynamic_agent_room"


def setup_logging() -> logging.Logger:
    """Configure app logging once. Controlled by LOG_LEVEL (default DEBUG)."""
    level_name = os.getenv("LOG_LEVEL", "DEBUG").strip().upper()
    level = getattr(logging, level_name, logging.DEBUG)

    root = logging.getLogger(LOGGER_NAME)
    if root.handlers:
        root.setLevel(level)
        return root

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)-5s | %(name)s | %(message)s",
            datefmt="%H:%M:%S",
        )
    )
    root.addHandler(handler)
    root.setLevel(level)
    root.propagate = False

    # Keep noisy third-party libs quieter unless LOG_LEVEL=DEBUG and LOG_HTTP=1.
    if os.getenv("LOG_HTTP", "").strip() not in {"1", "true", "TRUE", "yes"}:
        logging.getLogger("urllib3").setLevel(logging.WARNING)
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)

    return root


def get_logger(name: str | None = None) -> logging.Logger:
    setup_logging()
    if name:
        return logging.getLogger(f"{LOGGER_NAME}.{name}")
    return logging.getLogger(LOGGER_NAME)


def clip(text: str, limit: int = 160) -> str:
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "…"
