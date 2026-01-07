"""
Logging Utilities
=================

Centralized logging configuration for the trading bot.
"""

import logging
import sys
from pathlib import Path
from typing import Optional


_loggers: dict[str, logging.Logger] = {}
_initialized = False


def setup_logging(
    level: int = logging.INFO,
    log_file: Optional[str] = "extended_bot.log",
    log_format: Optional[str] = None,
) -> None:
    """
    Set up logging configuration for the bot.
    
    Args:
        level: Logging level (default: INFO)
        log_file: Path to log file (None to disable file logging)
        log_format: Custom log format string
    """
    global _initialized
    
    if log_format is None:
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    handlers: list[logging.Handler] = []
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter(log_format))
    handlers.append(console_handler)
    
    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(file_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        format=log_format,
        handlers=handlers,
        force=True,
    )
    
    _initialized = True


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Logger instance
    """
    global _initialized
    
    if not _initialized:
        setup_logging()
    
    if name not in _loggers:
        _loggers[name] = logging.getLogger(name)
    
    return _loggers[name]

