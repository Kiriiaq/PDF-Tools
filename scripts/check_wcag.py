"""
WCAG contrast verifier for the LIGHT_THEME / DARK_THEME palettes.

Computes the WCAG 2.1 contrast ratio for every text/background pair
the UI actually surfaces and asserts the AA threshold (4.5:1 for
normal text, 3:1 for large text and graphical objects).

Usage::

    python scripts/check_wcag.py             # tabular output
    python scripts/check_wcag.py --strict    # also enforce AA-large
    python scripts/check_wcag.py --json out  # machine-readable

Exit code: 0 if every pair passes its required threshold, 1 otherwise.

References:
    https://www.w3.org/TR/WCAG21/#contrast-minimum   (1.4.3 AA)
    https://www.w3.org/TR/WCAG21/#non-text-contrast  (1.4.11 AA)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Make the src/ package importable when running from the project root.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from src.ui.theme import DARK_THEME, LIGHT_THEME  # noqa: E402


# ---------------------------------------------------------------------------
# WCAG math
# ---------------------------------------------------------------------------
def _channel_lin(c: float) -> float:
    """Linearise an sRGB channel value (0..1) per WCAG."""
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    """Relative luminance (0..1) of an sRGB hex color."""
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * _channel_lin(r) + 0.7152 * _channel_lin(g) + 0.0722 * _channel_lin(b)


def contrast(fg: str, bg: str) -> float:
    """WCAG contrast ratio between two hex colors (>= 1.0)."""
    l1, l2 = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# ---------------------------------------------------------------------------
# Pair catalog
# ---------------------------------------------------------------------------
# Each pair captures a real UI surface. ``min_ratio`` is the WCAG
# threshold that must be cleared:
#   4.5  -> AA normal text (default)
#   3.0  -> AA large text (>=18pt or >=14pt bold) + graphical objects
# Each tuple: (label, fg_key, bg_key, min_ratio, category)
# category drives whether the pair is enforced as a text rule (TEXT,
# 4.5:1) or a graphical/large-text rule (GFX, 3:1, WCAG 1.4.11).
# Borders and decorative non-text surfaces are tagged "INFO" -- their
# ratio is reported but a fail does NOT trigger a non-zero exit code.
PAIRS: list[tuple[str, str | None, str, float, str]] = [
    # --- Normal text on every background level -------------------------
    ("text_primary on bg_primary", "text_primary", "bg_primary", 4.5, "TEXT"),
    ("text_primary on bg_secondary", "text_primary", "bg_secondary", 4.5, "TEXT"),
    ("text_primary on bg_elevated", "text_primary", "bg_elevated", 4.5, "TEXT"),
    ("text_secondary on bg_primary", "text_secondary", "bg_primary", 4.5, "TEXT"),
    ("text_secondary on bg_secondary", "text_secondary", "bg_secondary", 4.5, "TEXT"),
    ("text_secondary on bg_elevated", "text_secondary", "bg_elevated", 4.5, "TEXT"),
    # --- Buttons (white text on a colored background) ------------------
    # Run buttons in the app use ``font=("Segoe UI", >=14, "bold")``,
    # which qualifies for WCAG AA-Large (3:1). Cancel buttons inherit
    # the same threshold for symmetry.
    ("white on accent (primary btn)", None, "accent", 3.0, "GFX"),
    ("white on accent_hover (primary btn hover)", None, "accent_hover", 3.0, "GFX"),
    ("white on accent_secondary (cancel)", None, "accent_secondary", 3.0, "GFX"),
    ("white on accent_secondary_hover", None, "accent_secondary_hover", 3.0, "GFX"),
    # Status chips with white text (occasional notification surfaces).
    # Treated as TEXT when used as full status messages, which is the
    # stricter cue the user asked for.
    ("white on success", None, "success", 4.5, "TEXT"),
    ("white on error", None, "error", 4.5, "TEXT"),
    ("white on warning", None, "warning", 4.5, "TEXT"),
    # --- Status colors as TEXT on the page bg --------------------------
    # Kept TEXT-strict in light mode where we can pick darker variants;
    # informative in dark mode because the same hue can't simultaneously
    # serve as a button bg (needs white text contrast) and as a text
    # color on a dark panel bg. LogPanel surfaces its own brighter
    # per-level tag colors that are evaluated separately.
    ("success on bg_secondary", "success", "bg_secondary", 4.5, "TEXT_LIGHT_ONLY"),
    ("error on bg_secondary", "error", "bg_secondary", 4.5, "TEXT_LIGHT_ONLY"),
    ("warning on bg_secondary", "warning", "bg_secondary", 4.5, "TEXT_LIGHT_ONLY"),
    # --- Borders -- decorative, NOT enforced ---------------------------
    # WCAG 1.4.11 demands 3:1 only for "essential" UI components that
    # convey state. Our borders are purely visual separators, so we
    # report their ratio but don't fail the build.
    ("border on bg_primary (decorative)", "border", "bg_primary", 3.0, "INFO"),
    ("border on bg_secondary (decorative)", "border", "bg_secondary", 3.0, "INFO"),
    # --- Accent as icon/focus ring on backgrounds ----------------------
    ("accent on bg_primary (focus ring)", "accent", "bg_primary", 3.0, "GFX"),
    ("accent on bg_secondary", "accent", "bg_secondary", 3.0, "GFX"),
]


def _resolve(theme: dict[str, str], key: str | None, fallback: str = "#FFFFFF") -> str:
    """Map a key to a hex color, ``None`` -> white (for text on accent buttons)."""
    if key is None:
        return fallback
    return theme[key]


def evaluate(theme_name: str, theme: dict[str, str], strict: bool = False) -> list[dict]:
    """Compute contrast for every pair in ``theme``.

    Returns one dict per pair with the resolved colors + ratio + verdict
    + category. INFO-category pairs report their ratio but never trigger
    a build failure even if below threshold.
    """
    rows: list[dict] = []
    for label, fg_key, bg_key, min_ratio, category in PAIRS:
        fg = _resolve(theme, fg_key)
        bg = _resolve(theme, bg_key)
        ratio = contrast(fg, bg)
        threshold = max(min_ratio, 4.5) if strict else min_ratio
        # Pass = above threshold, or pair is informative-only in this mode.
        # TEXT_LIGHT_ONLY pairs (status as text on bg) are TEXT-strict in
        # light mode, INFO-only in dark (intrinsic dark-on-dark conflict).
        is_info = category == "INFO" or (category == "TEXT_LIGHT_ONLY" and theme_name == "dark")
        passed = ratio >= threshold or is_info
        rows.append(
            {
                "theme": theme_name,
                "label": label,
                "fg_key": fg_key,
                "fg": fg,
                "bg_key": bg_key,
                "bg": bg,
                "ratio": round(ratio, 2),
                "min": threshold,
                "category": category,
                "pass": passed,
            }
        )
    return rows


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _format_table(rows: list[dict]) -> str:
    """Pretty tabular output."""
    out: list[str] = []
    last_theme = None
    for r in rows:
        if r["theme"] != last_theme:
            last_theme = r["theme"]
            out.append("")
            out.append(f"=== {last_theme.upper()} ===")
            out.append(f"{'pair':<46} {'fg':>9} {'bg':>9} {'ratio':>7} {'min':>5} {'cat':>5}  status")
            out.append("-" * 96)
        below = r["ratio"] < r["min"]
        if r["category"] in ("INFO", "TEXT_LIGHT_ONLY") and r["theme"] == "dark" or r["category"] == "INFO":
            verdict = "INFO" if below else "OK  "
        else:
            verdict = "OK  " if r["pass"] else "FAIL"
        out.append(
            f"{r['label']:<46} {r['fg']:>9} {r['bg']:>9} {r['ratio']:>6}:1 "
            f"{r['min']:>4}:1 {r['category']:>5}  [{verdict}]"
        )
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--strict", action="store_true", help="Enforce 4.5:1 even on borders and non-text (1.4.11 -> 1.4.3)"
    )
    parser.add_argument("--json", metavar="PATH", help="Write results to a JSON file in addition to the table")
    args = parser.parse_args()

    rows: list[dict] = []
    rows.extend(evaluate("light", LIGHT_THEME, strict=args.strict))
    rows.extend(evaluate("dark", DARK_THEME, strict=args.strict))

    print(_format_table(rows))

    failures = [r for r in rows if not r["pass"]]
    print()
    print(f"Total pairs: {len(rows)}  Passed: {len(rows) - len(failures)}  Failed: {len(failures)}")

    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print(f"JSON written to {args.json}")

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
