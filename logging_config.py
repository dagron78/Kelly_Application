"""
Logging configuration for Payroll Report Builder.

This module provides centralized logging configuration with support for
both console and file output.
"""
import logging
import sys
from pathlib import Path
from datetime import datetime


def setup_logging(
    log_to_file: bool = True,
    log_level: int = logging.INFO,
    log_dir: str = "Reports/logs"
) -> logging.Logger:
    """
    Configure logging for the application.
    
    Args:
        log_to_file: Whether to also log to a file
        log_level: Logging level (default: INFO)
        log_dir: Directory for log files (default: Reports/logs)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("payroll_builder")
    logger.setLevel(log_level)
    
    # Clear any existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Prevent propagation to root logger
    logger.propagate = False
    
    # Console handler with colored output
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_format = logging.Formatter(
        '%(asctime)s │ %(levelname)-8s │ %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_to_file:
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        
        log_filename = f"payroll_builder_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        file_handler = logging.FileHandler(log_path / log_filename)
        file_handler.setLevel(logging.DEBUG)  # More detailed in file
        file_format = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
        
        logger.debug(f"Log file created: {log_path / log_filename}")
    
    return logger


def get_logger() -> logging.Logger:
    """
    Get the configured logger instance.
    
    Returns:
        Logger instance for payroll_builder
    """
    return logging.getLogger("payroll_builder")


class LoggerAdapter:
    """
    Adapter to use logging in places where print was used before.
    Provides backward compatibility with print-style calls.
    """
    
    def __init__(self, logger: logging.Logger = None):
        self.logger = logger or get_logger()
    
    def info(self, message: str):
        """Log info message."""
        self.logger.info(message)
    
    def debug(self, message: str):
        """Log debug message."""
        self.logger.debug(message)
    
    def warning(self, message: str):
        """Log warning message."""
        self.logger.warning(message)
    
    def error(self, message: str):
        """Log error message."""
        self.logger.error(message)
    
    def success(self, message: str):
        """Log success message (as INFO with checkmark)."""
        self.logger.info(f"✓ {message}")
    
    def step(self, step_num: int, message: str):
        """Log a step in the process."""
        self.logger.info(f"Step {step_num}: {message}")
