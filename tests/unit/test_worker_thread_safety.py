"""
Regression tests for the v1.0.x worker-thread safety fixes.

The previous architecture read Tk variables from background threads,
which raised "main thread is not in main loop" on certain Tk builds.
The fix: every page snapshots its Tk vars on the UI thread inside
``_run_*`` and passes the values as kwargs to ``_execute_*``. Worker
methods therefore receive plain Python primitives only.

These tests verify the contract by inspecting the signatures of the
``_execute_*`` worker methods and by exercising the per-op snapshot
helpers on the UI thread.
"""

from __future__ import annotations

import inspect

import pytest


@pytest.fixture()
def root(ctk_root):
    """Reuse the session-scoped CTk root from ``conftest``."""
    return ctk_root


# --------------------------------------------------------------------- #
# Worker functions accept ALL their inputs as parameters (no self.var.get)
# --------------------------------------------------------------------- #
class TestWorkerSignatures:
    """Every ``_execute_*`` method accepts every input as a parameter."""

    def _params(self, fn) -> set[str]:
        sig = inspect.signature(fn)
        return set(sig.parameters)

    def test_annotator_execute_signature(self, root):
        from src.ui.pages.annotator_page import AnnotatorPage

        page = AnnotatorPage(root)
        params = self._params(page._execute_annotation)
        # MUST receive the snapshot, not read from self via Tk vars.
        for name in ("text", "x", "y", "pages_arg", "style", "files", "output_dir"):
            assert name in params, f"missing {name!r} from annotator worker signature"
        page.destroy()

    def test_highlighter_execute_signature(self, root):
        from src.ui.pages.highlighter_page import HighlighterPage

        page = HighlighterPage(root)
        params = self._params(page._execute_highlighting)
        for name in ("highlight_words", "files", "suffix", "output_dir"):
            assert name in params, f"missing {name!r} from highlighter worker signature"
        page.destroy()

    def test_extractor_execute_signature(self, root):
        from src.ui.pages.extractor_page import ExtractorPage

        page = ExtractorPage(root)
        params = self._params(page._execute_extraction)
        for name in (
            "files",
            "output_dir",
            "export_format",
            "include_screenshots",
            "include_all_fields",
            "screenshot_context_px",
        ):
            assert name in params, f"missing {name!r} from extractor worker signature"
        page.destroy()

    def test_renamer_execute_signature(self, root):
        from src.ui.pages.renamer_page import RenamerPage

        page = RenamerPage(root)
        params = self._params(page._execute_renaming)
        for name in (
            "files",
            "template",
            "lowercase",
            "replace_spaces",
            "max_length",
            "handle_duplicates",
        ):
            assert name in params, f"missing {name!r} from renamer worker signature"
        page.destroy()

    def test_toolkit_execute_signature(self, root):
        from src.ui.pages.toolkit_page import ToolkitPage

        page = ToolkitPage(root)
        params = self._params(page._execute_operation)
        for name in (
            "current_op",
            "files",
            "image_files",
            "output_dir",
            "reorder_snapshot",
            "options",
        ):
            assert name in params, f"missing {name!r} from toolkit worker signature"
        page.destroy()


# --------------------------------------------------------------------- #
# The options snapshot built by ToolkitPage._snapshot_options is plain
# data (dict of primitives) -- workers can safely consume it.
# --------------------------------------------------------------------- #
class TestToolkitOptionsSnapshot:
    def test_snapshot_returns_plain_dict(self, root):
        from src.ui.pages.toolkit_page import ToolkitPage

        page = ToolkitPage(root)
        # Pick an op to populate the option widgets.
        page._select_operation("compress")
        snap = page._snapshot_options()
        assert isinstance(snap, dict)
        # No Tk variables should leak through.
        for value in snap.values():
            assert not hasattr(value, "_tk"), f"snapshot leaks a Tk var: {value!r}"
        page.destroy()


# --------------------------------------------------------------------- #
# Annotator placeholder bug: the placeholder must not be captured as
# user input even when the user hits Run before focusing the textbox.
# --------------------------------------------------------------------- #
class TestAnnotatorPlaceholder:
    def test_placeholder_is_not_run_input(self, root, monkeypatch):
        from src.ui.pages.annotator_page import AnnotatorPage

        page = AnnotatorPage(root)
        warned: list[str] = []
        monkeypatch.setattr(page, "log_warning", lambda msg: warned.append(msg))
        # Place a fake file so the file check doesn't bail first.
        page.files = ["fake.pdf"]
        # Sanity: placeholder is active and the textbox shows it.
        assert page._annot_placeholder_active is True
        page._run_annotation()
        # Must log the "no text" warning, NOT proceed with the placeholder.
        assert any("Aucun texte" in w for w in warned)
        page.destroy()


# --------------------------------------------------------------------- #
# Highlighter SUCCESS-after-ERROR contradiction (regression guard).
# --------------------------------------------------------------------- #
class TestHighlighterCompleteHandling:
    def test_failure_does_not_emit_success(self, root, monkeypatch):
        from src.ui.pages.highlighter_page import HighlighterPage
        from src.utils.threading_utils import TaskResult, TaskStatus

        page = HighlighterPage(root)
        calls: dict[str, list[str]] = {"success": [], "error": []}
        monkeypatch.setattr(page, "log_success", lambda m: calls["success"].append(m))
        monkeypatch.setattr(page, "log_error", lambda m: calls["error"].append(m))

        # Simulate a worker that failed.
        page._handle_complete(TaskResult(status=TaskStatus.FAILED, error="boom"))
        assert calls["success"] == [], "FAILED workers must never emit a SUCCESS log"
        page.destroy()

    def test_empty_result_does_not_emit_success(self, root, monkeypatch):
        """Empty list (no PDFs were processed) must not log SUCCESS."""
        from src.ui.pages.highlighter_page import HighlighterPage
        from src.utils.threading_utils import TaskResult, TaskStatus

        page = HighlighterPage(root)
        calls: dict[str, list[str]] = {"success": [], "warning": []}
        monkeypatch.setattr(page, "log_success", lambda m: calls["success"].append(m))
        monkeypatch.setattr(page, "log_warning", lambda m: calls["warning"].append(m))

        page._handle_complete(TaskResult(status=TaskStatus.COMPLETED, result=[]))
        # No SUCCESS; instead, a WARNING ("aucun fichier traité").
        assert calls["success"] == []
        assert any("Aucun fichier" in w for w in calls["warning"])
        page.destroy()


# --------------------------------------------------------------------- #
# Lot E (audit D-A2) — WorkerThread tolère un target sans kwargs réservés
# --------------------------------------------------------------------- #
class TestWorkerThreadIntrospection:
    """``WorkerThread`` n'injecte ``progress_callback`` / ``is_cancelled``
    que si le target les accepte. Un target nu ne doit donc PAS lever
    de ``TypeError: got unexpected keyword argument``.
    """

    def test_target_without_reserved_kwargs_runs_to_completion(self):
        """Un target lambda sans aucun kwarg réservé doit s'exécuter."""
        import threading

        from src.utils.threading_utils import TaskStatus, WorkerThread

        done = threading.Event()
        result_holder: dict[str, object] = {}

        def _target() -> str:
            return "ok"

        def _on_complete(res):
            result_holder["res"] = res
            done.set()

        w = WorkerThread(target=_target, on_complete=_on_complete)
        w.start()

        # Attend la fin du worker (généralement <50 ms).
        assert done.wait(timeout=3.0), "worker did not finish in time"
        res = result_holder.get("res")
        assert res is not None
        # ``res`` est un TaskResult ; doit être COMPLETED, pas FAILED.
        assert res.status == TaskStatus.COMPLETED, (
            f"target without kwargs must not raise TypeError; got status={res.status}, "
            f"error={getattr(res, 'error', None)!r}"
        )
        assert res.result == "ok"


# --------------------------------------------------------------------- #
# Lot E (audit D-A4) — input_label sur les dataclasses de résultats
# --------------------------------------------------------------------- #
class TestInputLabelHarmonisation:
    """Audit D-A4 — Toute dataclass de résultat doit exposer une
    propriété ``input_label`` (basename humain) pour éviter le piège
    "le toolkit met dans ``input_files``, le renamer dans ``input_path``".
    """

    def test_operation_result_has_input_label(self):
        from src.modules.toolkit import OperationResult, OperationType

        r = OperationResult(
            success=False,
            operation=OperationType.COMPRESS,
            input_files=[r"X:\lab\paper.pdf"],
        )
        assert r.input_label == "paper.pdf"

    def test_operation_result_empty_input_files_returns_questionmark(self):
        from src.modules.toolkit import OperationResult, OperationType

        r = OperationResult(success=False, operation=OperationType.MERGE)
        assert r.input_label == "?"

    def test_rename_result_has_input_label(self):
        from src.modules.renamer import RenameResult

        r = RenameResult(input_path=r"X:\lab\Doe-2023.pdf", success=True)
        assert r.input_label == "Doe-2023.pdf"
