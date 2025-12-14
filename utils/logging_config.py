#!/usr/bin/env python3
"""
Centralized logging configuration for the data pipeline.

This module provides a single point of configuration for logging across
all pipeline modules to avoid duplicate handlers and ensure consistent
logging behavior.
"""

import logging
import sys
from typing import Optional


def setup_logging(
    level: int = logging.INFO,
    format_string: Optional[str] = None,
    force: bool = False,
) -> None:
    """
    Configure logging for the application.

    This function should be called once at application startup.
    Subsequent calls will be ignored unless force=True.

    Args:
        level: Logging level (default: logging.INFO)
        format_string: Optional custom format string
        force: If True, reconfigure logging even if already configured
    """
    # Check if logging is already configured
    root_logger = logging.getLogger()
    if root_logger.handlers and not force:
        return

    # Default format string
    if format_string is None:
        format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Configure root logger
    logging.basicConfig(
        level=level,
        format=format_string,
        handlers=[logging.StreamHandler(sys.stdout)],
        force=force,
    )
