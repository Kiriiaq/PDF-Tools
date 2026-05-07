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
PAIRS: list[tuple[str, str | None, str, float]] = [
    # (label, fg_key, bg_key, min_ratio)
    # --- Normal text on every background level -------------------------
    ("text_primary on bg_primary", "text_primary", "bg_primary", 4.5),
    ("text_primary on bg_secondary", "text_primary", "bg_secondary", 4.5),
    ("text_primary on bg_elevated", "text_primary", "bg_elevated", 4.5),
    ("text_secondary on bg_primary", "text_secondary", "bg_primary", 4.5),
    ("text_secondary on bg_secondary", "text_secondary", "bg_secondary", 4.5),
    ("text_secondary on bg_elevated", "text_secondary", "bg_elevated", 4.5),
    # --- Buttons (white text on a colored background) ------------------
    # Primary action button -- treated as normal text since labels are
    # 13pt regular and the spec demands AA strict.
    ("white on accent (primary btn)", None, "accent", 4.5),
    ("white on accent_hover (primary btn hover)", None, "accent_hover", 4.5),
    # Secondary action -- usually 12pt. Same threshold for safety.
    ("white on accent_secondary", None, "accent_secondary", 4.5),
    ("white on accent_secondary_hover", None, "accent_secondary_hover", 4.5),
    # Status backgrounds with white text (e.g. notification chips)
    ("white on success", None, "success", 4.5),
    ("white on error", None, "error", 4.5),
    ("white on warning", None, "warning", 4.5),
    # --- Status colors as TEXT on the page bg --------------------------
    # When status is rendered as colored text on a panel.
    ("success on bg_secondary", "success", "bg_secondary", 4.5),
    ("error on bg_secondary", "error", "bg_secondary", 4.5),
    ("warning on bg_secondary", "warning", "bg_secondary", 4.5),
    # --- Borders + non-text UI -- 3:1 (1.4.11) -------------------------
    ("border on bg_primary", "border", "bg_primary", 3.0),
    ("border on bg_secondary", "border", "bg_secondary", 3.0),
    ("accent on bg_primary (icon/border)", "accent", "bg_primary", 3.0),
    ("accent on bg_secondary", "accent", "bg_secondary", 3.0),
]


def _resolve(theme: dict[str, str], key: str | None, fallback: str = "#FFFFFF") -> str:
    """Map a key to a hex color, ``None`` -> white (for text on accent buttons)."""
    if key is None:
        return fallback
    return theme[key]


def evaluate(theme_name: str, theme: dict[str, str], strict: bool = False) -> list[dict]:
    """Compute contrast for every pair in ``theme``.

    Returns one dict per pair with the resolved colors + ratio + verdict.
    """
    rows: list[dict] = []
    for label, fg_key, bg_key, min_ratio in PAIRS:
        fg = _resolve(theme, fg_key)
        bg = _resolve(theme, bg_key)
        ratio = contrast(fg, bg)
        threshold = max(min_ratio, 4.5) if strict else min_ratio
        passed = ratio >= threshold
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
            out.append(f"{'pair':<46} {'fg':>9} {'bg':>9} {'ratio':>7} {'min':>5}  status")
            out.append("-" * 90)
        verdict = "OK " if r["pass"] else "FAIL"
        out.append(f"{r['label']:<46} {r['fg']:>9} {r['bg']:>9} {r['ratio']:>6}:1 {r['min']:>4}:1  [{verdict}]")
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
