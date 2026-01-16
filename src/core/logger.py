"""
Unified logging system for PDF Tools Pro.
Thread-safe logging with real-time UI updates.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Callable, List
from queue import Queue
from enum import Enum
from threading import Lock
from dataclasses import dataclass


class LogLevel(Enum):
    """Log level enumeration."""
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    SUCCESS = 25  # Custom level between INFO and WARNING


@dataclass
class LogEntry:
    """Log entry dataclass."""
    timestamp: datetime
    level: LogLevel
    message: str
    module: str = ""
    details: str = ""

    def format(self, include_timestamp: bool = True) -> str:
        """Format log entry as string."""
        parts = []
        if include_timestamp:
            parts.append(f"[{self.timestamp.strftime('%H:%M:%S')}]")
        parts.append(f"[{self.level.name}]")
        if self.module:
            parts.append(f"[{self.module}]")
        parts.append(self.message)
        return " ".join(parts)


class Logger:
    """Thread-safe logger with queue-based UI updates."""

    _instance: Optional['Logger'] = None
    _lock = Lock()

    def __new__(cls):
        """Singleton pattern."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        """Initialize logger."""
        if self._initialized:
            return

        self._initialized = True
        self._log_queue: Queue = Queue()
        self._callbacks: List[Callable[[LogEntry], None]] = []
        self._log_level = LogLevel.INFO
        self._log_file: Optional[Path] = None
        self._file_handler: Optional[logging.FileHandler] = None
        self._entries: List[LogEntry] = []
        self._max_entries = 1000

        # Add custom SUCCESS level to logging
        logging.addLevelName(LogLevel.SUCCESS.value, "SUCCESS")

        # Setup standard Python logging
        self._logger = logging.getLogger("PDFToolsPro")
        self._logger.setLevel(logging.DEBUG)

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        )
        self._logger.addHandler(console_handler)

    def set_log_level(self, level: LogLevel):
        """Set the minimum log level."""
        self._log_level = level
        self._logger.setLevel(level.value)

    def set_log_file(self, path: str):
        """Set log file path."""
        self._log_file = Path(path)
        self._log_file.parent.mkdir(parents=True, exist_ok=True)

        if self._file_handler:
            self._logger.removeHandler(self._file_handler)

        self._file_handler = logging.FileHandler(
            self._log_file,
            encoding='utf-8'
        )
        self._file_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        )
        self._logger.addHandler(self._file_handler)

    def add_callback(self, callback: Callable[[LogEntry], None]):
        """Add a callback for log entries (for UI updates)."""
        self._callbacks.append(callback)

    def remove_callback(self, callback: Callable[[LogEntry], None]):
        """Remove a callback."""
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    def _log(self, level: LogLevel, message: str, module: str = "", details: str = ""):
        """Internal log method."""
        if level.value < self._log_level.value:
            return

        entry = LogEntry(
            timestamp=datetime.now(),
            level=level,
            message=message,
            module=module,
            details=details
        )

        # Store entry
        self._entries.append(entry)
        if len(self._entries) > self._max_entries:
            self._entries.pop(0)

        # Put in queue for async processing
        self._log_queue.put(entry)

        # Log to Python logger
        self._logger.log(level.value, f"[{module}] {message}" if module else message)

        # Notify callbacks
        for callback in self._callbacks:
            try:
                callback(entry)
            except Exception:
                pass

    def debug(self, message: str, module: str = "", details: str = ""):
        """Log debug message."""
        self._log(LogLevel.DEBUG, message, module, details)

    def info(self, message: str, module: str = "", details: str = ""):
        """Log info message."""
        self._log(LogLevel.INFO, message, module, details)

    def success(self, message: str, module: str = "", details: str = ""):
        """Log success message."""
        self._log(LogLevel.SUCCESS, message, module, details)

    def warning(self, message: str, module: str = "", details: str = ""):
        """Log warning message."""
        self._log(LogLevel.WARNING, message, module, details)

    def error(self, message: str, module: str = "", details: str = ""):
        """Log error message."""
        self._log(LogLevel.ERROR, message, module, details)

    def get_entries(self, level: Optional[LogLevel] = None,
                    module: Optional[str] = None,
                    limit: int = 100) -> List[LogEntry]:
        """Get log entries with optional filtering."""
        entries = self._entries[-limit:]

        if level:
            entries = [e for e in entries if e.level.value >= level.value]

        if module:
            entries = [e for e in entries if e.module == module]

        return entries

    def clear(self):
        """Clear all log entries."""
        self._entries.clear()
        while not self._log_queue.empty():
            self._log_queue.get()

    def get_queue(self) -> Queue:
        """Get the log queue for async processing."""
        return self._log_queue

    def export_logs(self, path: str, format: str = "txt"):
        """Export logs to file."""
        with open(path, 'w', encoding='utf-8') as f:
            if format == "txt":
                for entry in self._entries:
                    f.write(entry.format() + "\n")
            elif format == "csv":
                f.write("timestamp,level,module,message,details\n")
                for entry in self._entries:
                    f.write(f'"{entry.timestamp}","{entry.level.name}",'
                           f'"{entry.module}","{entry.message}","{entry.details}"\n')


# Convenience functions
def get_logger() -> Logger:
    """Get the singleton logger instance."""
    return Logger()


def log_info(message: str, module: str = ""):
    """Log info message."""
    get_logger().info(message, module)


def log_error(message: str, module: str = ""):
    """Log error message."""
    get_logger().error(message, module)


def log_success(message: str, module: str = ""):
    """Log success message."""
    get_logger().success(message, module)


def log_warning(message: str, module: str = ""):
    """Log warning message."""
    get_logger().warning(message, module)


def log_debug(message: str, module: str = ""):
    """Log debug message."""
    get_logger().debug(message, module)
