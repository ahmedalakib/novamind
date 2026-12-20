"""Rotating file logging setup for NovaMind desktop builds."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from myai.config import LOG_FILE_PATH, ensure_data_dir

_CONFIGURED = False


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure a persistent rotating log file under %LOCALAPPDATA%\\NovaMind\\logs."""
    global _CONFIGURED
    logger = logging.getLogger("novamind")
    if _CONFIGURED:
        return logger

    ensure_data_dir()
    logger.setLevel(level)
    logger.propagate = False

    handler = RotatingFileHandler(
        str(LOG_FILE_PATH),
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    _CONFIGURED = True
    return logger
