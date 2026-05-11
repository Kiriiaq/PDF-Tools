"""
Threading utilities for PDF Tools Pro.
Unified worker pattern for background processing.
"""

import inspect
import logging
import threading
import time
import traceback
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


def _target_accepts_kwarg(target: Callable, name: str) -> bool:
    """Audit RES-5 : verifie qu'un target accepte ``name`` en kwarg.

    Retourne True si la signature inspectable de ``target`` declare
    ``name`` (ou un **kwargs catch-all). Si l'introspection echoue
    (callable C, lambda exotique...), retourne True par defaut pour
    ne pas casser le comportement historique.
    """
    try:
        sig = inspect.signature(target)
    except (TypeError, ValueError):
        # Built-in / C-extension : on suppose acceptant (comportement
        # historique pre-RES-5).
        return True
    params = sig.parameters
    if name in params:
        return True
    # **kwargs catch-all
    return any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())


class TaskStatus(Enum):
    """Task status enumeration."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskResult:
    """Result of a background task."""

    status: TaskStatus
    result: Any = None
    error: str | None = None
    elapsed_time: float = 0.0


class WorkerThread(threading.Thread):
    """Worker thread for background tasks with progress callback."""

    def __init__(
        self,
        target: Callable,
        args: tuple = (),
        kwargs: dict = None,
        on_progress: Callable[[float, str], None] | None = None,
        on_complete: Callable[[TaskResult], None] | None = None,
        on_error: Callable[[str], None] | None = None,
    ):
        """Initialize worker thread."""
        super().__init__(daemon=True)

        self._target = target
        self._args = args
        self._kwargs = kwargs or {}
        self._on_progress = on_progress
        self._on_complete = on_complete
        self._on_error = on_error

        self._cancelled = threading.Event()
        self._paused = threading.Event()
        self._result: TaskResult | None = None
        self._progress = 0.0
        self._status_message = ""

    def run(self):
        """Run the worker task."""
        start_time = time.time()

        try:
            # Audit RES-5 : on n'injecte progress_callback / is_cancelled
            # que si le target les accepte (signature inspectable). Avant
            # cette correction, l'injection systematique levait un
            # TypeError pour tout target ne supportant pas ces kwargs.
            # Les pages metier passent toutes par un wrapper acceptant
            # ces deux kwargs, donc le comportement reste inchange a
            # l'usage normal.
            if self._on_progress and _target_accepts_kwarg(self._target, "progress_callback"):
                self._kwargs["progress_callback"] = self._report_progress

            if _target_accepts_kwarg(self._target, "is_cancelled"):
                self._kwargs["is_cancelled"] = lambda: self._cancelled.is_set()

            result = self._target(*self._args, **self._kwargs)

            elapsed = time.time() - start_time
            self._result = TaskResult(status=TaskStatus.COMPLETED, result=result, elapsed_time=elapsed)

            if self._on_complete:
                self._on_complete(self._result)

        except Exception as e:
            # Audit D-8 : journaliser la stack complete -- avant cette
            # correction, str(e) seul perdait toute la traceback et
            # rendait le diagnostic des crashs metier impossible.
            elapsed = time.time() - start_time
            error_msg = str(e)
            tb = traceback.format_exc()
            logger.exception(
                "WorkerThread target %r raised: %s",
                getattr(self._target, "__name__", self._target),
                error_msg,
            )

            self._result = TaskResult(
                status=TaskStatus.FAILED,
                error=error_msg,
                elapsed_time=elapsed,
            )
            # On expose la traceback en attribut pour les callers qui
            # veulent l'afficher dans les logs UI (option, non-breaking).
            try:
                self._result.traceback = tb  # type: ignore[attr-defined]
            except Exception:
                pass

            if self._on_error:
                self._on_error(error_msg)

            if self._on_complete:
                self._on_complete(self._result)

    def _report_progress(self, progress: float, message: str = ""):
        """Report progress to callback."""
        self._progress = progress
        self._status_message = message

        if self._on_progress:
            self._on_progress(progress, message)

    def cancel(self):
        """Cancel the task."""
        self._cancelled.set()

    def pause(self):
        """Pause the task."""
        self._paused.set()

    def resume(self):
        """Resume the task."""
        self._paused.clear()

    @property
    def is_cancelled(self) -> bool:
        """Check if task is cancelled."""
        return self._cancelled.is_set()

    @property
    def is_paused(self) -> bool:
        """Check if task is paused."""
        return self._paused.is_set()

    @property
    def progress(self) -> float:
        """Get current progress."""
        return self._progress

    @property
    def result(self) -> TaskResult | None:
        """Get task result."""
        return self._result


class TaskRunner:
    """Task runner with thread pool for batch operations."""

    def __init__(self, max_workers: int = 4):
        """Initialize task runner."""
        self._max_workers = max_workers
        self._executor: ThreadPoolExecutor | None = None
        self._futures: dict[str, Future] = {}
        self._results: dict[str, TaskResult] = {}
        self._cancelled = threading.Event()
        self._lock = threading.Lock()

    def start(self):
        """Start the task runner."""
        if not self._executor:
            self._executor = ThreadPoolExecutor(max_workers=self._max_workers)
            self._cancelled.clear()

    def stop(self):
        """Stop the task runner and cancel all tasks."""
        self._cancelled.set()
        if self._executor:
            self._executor.shutdown(wait=False)
            self._executor = None
        self._futures.clear()

    def submit(self, task_id: str, func: Callable, *args, **kwargs) -> bool:
        """Submit a task for execution."""
        if not self._executor:
            self.start()

        try:
            future = self._executor.submit(func, *args, **kwargs)
            with self._lock:
                self._futures[task_id] = future
            return True
        except Exception:
            return False

    def cancel(self, task_id: str) -> bool:
        """Cancel a specific task."""
        with self._lock:
            if task_id in self._futures:
                return self._futures[task_id].cancel()
        return False

    def cancel_all(self):
        """Cancel all running tasks."""
        self._cancelled.set()
        with self._lock:
            for future in self._futures.values():
                future.cancel()

    def is_cancelled(self) -> bool:
        """Check if runner is cancelled."""
        return self._cancelled.is_set()

    def get_result(self, task_id: str, timeout: float = None) -> TaskResult | None:
        """Get result of a task."""
        with self._lock:
            if task_id not in self._futures:
                return None
            future = self._futures[task_id]

        try:
            result = future.result(timeout=timeout)
            return TaskResult(status=TaskStatus.COMPLETED, result=result)
        except Exception as e:
            return TaskResult(status=TaskStatus.FAILED, error=str(e))

    def is_complete(self, task_id: str) -> bool:
        """Check if task is complete."""
        with self._lock:
            if task_id in self._futures:
                return self._futures[task_id].done()
        return False

    def run_batch(
        self,
        tasks: list[tuple],
        on_progress: Callable[[int, int, str], None] | None = None,
        on_complete: Callable[[list[TaskResult]], None] | None = None,
    ) -> list[TaskResult]:
        """Run multiple tasks and collect results."""
        self.start()
        results = []
        total = len(tasks)

        # Submit all tasks
        for task_id, func, args, kwargs in tasks:
            if self._cancelled.is_set():
                break
            self.submit(task_id, func, *args, **kwargs)

        # Collect results
        for i, (task_id, _, _, _) in enumerate(tasks):
            if self._cancelled.is_set():
                results.append(TaskResult(status=TaskStatus.CANCELLED))
                continue

            result = self.get_result(task_id)
            results.append(result)

            if on_progress:
                on_progress(i + 1, total, task_id)

        if on_complete:
            on_complete(results)

        return results

    @property
    def active_count(self) -> int:
        """Get number of active tasks."""
        with self._lock:
            return sum(1 for f in self._futures.values() if not f.done())


class ProgressTracker:
    """Track progress across multiple operations."""

    def __init__(self, total_steps: int = 100):
        """Initialize progress tracker."""
        self._total_steps = total_steps
        self._current_step = 0
        self._sub_progress = 0.0
        self._message = ""
        self._lock = threading.Lock()
        self._callbacks: list[Callable[[float, str], None]] = []

    def add_callback(self, callback: Callable[[float, str], None]):
        """Add progress callback."""
        self._callbacks.append(callback)

    def set_total_steps(self, total: int):
        """Set total number of steps."""
        self._total_steps = max(1, total)

    def advance_step(self, message: str = ""):
        """Advance to next step."""
        with self._lock:
            self._current_step = min(self._current_step + 1, self._total_steps)
            self._sub_progress = 0.0
            self._message = message
        self._notify()

    def set_sub_progress(self, progress: float, message: str = ""):
        """Set progress within current step."""
        with self._lock:
            self._sub_progress = max(0.0, min(1.0, progress))
            if message:
                self._message = message
        self._notify()

    def _notify(self):
        """Notify all callbacks of progress update."""
        progress = self.progress
        message = self._message

        for callback in self._callbacks:
            try:
                callback(progress, message)
            except Exception:
                pass

    @property
    def progress(self) -> float:
        """Get overall progress as percentage."""
        with self._lock:
            if self._total_steps == 0:
                return 100.0

            step_size = 100.0 / self._total_steps
            base = (self._current_step - 1) * step_size if self._current_step > 0 else 0
            return base + (self._sub_progress * step_size)

    @property
    def current_step(self) -> int:
        """Get current step number."""
        return self._current_step

    @property
    def total_steps(self) -> int:
        """Get total steps."""
        return self._total_steps

    def reset(self):
        """Reset progress tracker."""
        with self._lock:
            self._current_step = 0
            self._sub_progress = 0.0
            self._message = ""
