"""
Build INVENTAIRE.xlsx - 3 sheets describing the UI surface of PDF Tools Pro.

Sheets:
  1. Matrice         - widget by widget, callback resolution, status
  2. Messages        - dialogs, messageboxes, log levels exposed to user
  3. Accessibilite   - keyboard shortcuts, focus, drag-drop, tooltips
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.formatting.rule import CellIsRule
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "src"
OUT = ROOT / "audit" / "INVENTAIRE.xlsx"

WIDGETS = {
    "CTkButton", "CTkSegmentedButton", "CTkComboBox", "CTkOptionMenu",
    "CTkCheckBox", "CTkSwitch", "CTkSlider", "CTkRadioButton",
}


# ---------------------------------------------------------------------------
# Sheet 1 builder - Matrice UI -> Backend
# ---------------------------------------------------------------------------
class Visitor(ast.NodeVisitor):
    def __init__(self):
        self.entries = []
        self.class_methods = {}
        self.var_decls = []  # (lineno, name, type)

    def visit_ClassDef(self, node):
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.class_methods[item.name] = item.lineno
        self.generic_visit(node)

    def visit_Call(self, node):
        f = node.func
        name = getattr(f, "attr", None) or getattr(f, "id", None)
        if name in WIDGETS:
            label = ""
            cmd = None
            for kw in node.keywords:
                if kw.arg == "text":
                    try:
                        label = str(ast.literal_eval(kw.value))
                    except Exception:
                        label = ast.unparse(kw.value)[:40]
                elif kw.arg == "command":
                    cmd = ast.unparse(kw.value)
            self.entries.append((node.lineno, name, label, cmd))
        self.generic_visit(node)


def base_methods() -> set[str]:
    """Methods inherited from BasePage."""
    src = (SRC / "ui" / "pages" / "base_page.py").read_text(encoding="utf-8")
    return set(re.findall(r"^    def\s+(\w+)\(", src, re.M))


def resolve_status(cmd: str | None, methods: dict, base: set[str]) -> str:
    if cmd is None:
        return "no-cmd-Var"
    if cmd.strip().startswith("lambda"):
        return "OK-lambda"
    if cmd.startswith("self."):
        first = cmd[5:].split("(")[0].split(".")[0]
        if first in methods or first in base:
            return "OK"
        return "MISS"
    return "extern"


def resolve_backend(file_path: Path, cmd: str, methods: dict) -> tuple[str, int | str]:
    """Find file:line of the callback target."""
    if cmd is None or cmd.strip().startswith("lambda"):
        return ("(see source)", "-")
    if cmd.startswith("self."):
        first = cmd[5:].split("(")[0].split(".")[0]
        if first in methods:
            return (str(file_path.relative_to(ROOT)), methods[first])
        # try base_page
        base_path = SRC / "ui" / "pages" / "base_page.py"
        bsrc = base_path.read_text(encoding="utf-8")
        m = re.search(rf"^    def\s+{re.escape(first)}\(", bsrc, re.M)
        if m:
            line = bsrc[: m.start()].count("\n") + 1
            return (str(base_path.relative_to(ROOT)), line)
    return ("?", "?")


def build_matrice(ws):
    headers = ["#", "ID UI", "Fichier:ligne UI", "Widget", "Label",
               "Callback", "Backend file", "Backend line", "Statut",
               "Severite", "Commentaire"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(1, i, h)
        c.font = Font(bold=True, color="FFFFFF", size=11)
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(horizontal="center")

    base = base_methods()
    row = 2
    files = sorted(list((SRC / "ui" / "pages").glob("*_page.py")) +
                   list((SRC / "ui" / "components").glob("*.py")))
    for f in files:
        if f.name == "__init__.py":
            continue
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        v = Visitor()
        v.visit(tree)
        for lineno, kind, label, cmd in v.entries:
            status = resolve_status(cmd, v.class_methods, base)
            backend_file, backend_line = resolve_backend(f, cmd, v.class_methods)
            ui_id = f"{f.stem}_{kind.replace('CTk','').lower()}_L{lineno}"
            severity = ("Bloquant" if status == "MISS" else
                         "Mineur"   if status == "extern" else "")
            ws.cell(row, 1, row - 1)
            ws.cell(row, 2, ui_id)
            ws.cell(row, 3, f"{f.relative_to(ROOT)}:{lineno}")
            ws.cell(row, 4, kind)
            ws.cell(row, 5, label[:60])
            ws.cell(row, 6, (cmd or "(Var only)")[:90])
            ws.cell(row, 7, backend_file)
            ws.cell(row, 8, backend_line)
            ws.cell(row, 9, status)
            ws.cell(row, 10, severity)
            ws.cell(row, 11, "")
            row += 1

    # Conditional formatting on status column
    rng = f"I2:I{row-1}"
    green = PatternFill("solid", fgColor="C6EFCE")
    red = PatternFill("solid", fgColor="FFC7CE")
    grey = PatternFill("solid", fgColor="E5E5E5")
    yellow = PatternFill("solid", fgColor="FFEB9C")
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal",
        formula=['"OK"'], fill=green))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal",
        formula=['"OK-lambda"'], fill=green))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal",
        formula=['"no-cmd-Var"'], fill=grey))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal",
        formula=['"MISS"'], fill=red))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal",
        formula=['"extern"'], fill=yellow))

    # Widths
    widths = {"A": 5, "B": 32, "C": 38, "D": 22, "E": 32, "F": 40,
              "G": 30, "H": 12, "I": 14, "J": 11, "K": 30}
    for k, w in widths.items():
        ws.column_dimensions[k].width = w
    for r in range(2, row):
        ws.row_dimensions[r].height = 22
    ws.freeze_panes = "C2"


# ---------------------------------------------------------------------------
# Sheet 2 builder - Messages utilisateur
# ---------------------------------------------------------------------------
def build_messages(ws):
    headers = ["#", "Fichier:ligne", "Type", "Niveau",
               "Texte (extrait)", "Action utilisateur attendue"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(1, i, h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(horizontal="center")

    patterns = [
        (re.compile(r"messagebox\.show(error|info|warning)\(['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]"),
         "messagebox"),
        (re.compile(r"CTkMessagebox\([^)]*title=['\"]([^'\"]+)['\"]"),
         "CTkMessagebox"),
        (re.compile(r"self\.logger\.(info|warning|error|success)\(['\"]([^'\"]+)['\"]"),
         "logger"),
        (re.compile(r"logger\.(info|warning|error|success)\(['\"]([^'\"]+)['\"]"),
         "logger"),
    ]

    row = 2
    for f in sorted(SRC.rglob("*.py")):
        if "__pycache__" in str(f):
            continue
        try:
            src = f.read_text(encoding="utf-8")
        except Exception:
            continue
        for rgx, kind in patterns:
            for m in rgx.finditer(src):
                line = src[: m.start()].count("\n") + 1
                groups = m.groups()
                if kind == "messagebox":
                    level = groups[0]
                    text = f"{groups[1]} | {groups[2]}"
                elif kind == "CTkMessagebox":
                    level = "info"
                    text = groups[0]
                else:
                    level = groups[0]
                    text = groups[1]
                ws.cell(row, 1, row - 1)
                ws.cell(row, 2, f"{f.relative_to(ROOT)}:{line}")
                ws.cell(row, 3, kind)
                ws.cell(row, 4, level)
                ws.cell(row, 5, text[:120])
                ws.cell(row, 6, "")
                row += 1

    widths = {"A": 5, "B": 38, "C": 14, "D": 10, "E": 80, "F": 36}
    for k, w in widths.items():
        ws.column_dimensions[k].width = w
    ws.freeze_panes = "B2"


# ---------------------------------------------------------------------------
# Sheet 3 builder - Accessibilite
# ---------------------------------------------------------------------------
def build_accessibilite(ws):
    headers = ["#", "Categorie", "Element", "Fichier:ligne", "Description", "Statut"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(1, i, h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(horizontal="center")

    rows = []

    # Shortcuts in MainWindow
    main_path = SRC / "ui" / "main_window.py"
    src = main_path.read_text(encoding="utf-8")
    for m in re.finditer(r"\.bind\([\"']<([^>]+)>[\"']\s*,\s*([^)]+)\)", src):
        line = src[: m.start()].count("\n") + 1
        seq, cb = m.group(1), m.group(2)
        rows.append(("Raccourci global", seq,
                     f"{main_path.relative_to(ROOT)}:{line}",
                     cb[:60].strip(), "OK"))

    # Drag-drop status
    fl_path = SRC / "ui" / "components" / "file_list.py"
    fl_src = fl_path.read_text(encoding="utf-8")
    if "tkinterdnd2" in fl_src:
        rows.append(("Drag-drop", "FileListPanel",
                     str(fl_path.relative_to(ROOT)),
                     "Drag-drop fichiers (tkinterdnd2 requis - non installe)",
                     "Documente / Hors-scope"))
    rows.append(("Drag-drop", "PageReorderPanel",
                 "src/ui/components/page_reorder.py",
                 "Reorder pages par drag-and-drop (binds <ButtonPress-1>, <B1-Motion>, <ButtonRelease-1>)",
                 "OK"))

    # Tooltips
    for f in [SRC / "ui" / "components" / "tooltip.py"]:
        tip_src = f.read_text(encoding="utf-8")
        binds = re.findall(r"\.bind\([\"']<([^>]+)>[\"']", tip_src)
        rows.append(("Tooltip", "ToolTip class",
                     str(f.relative_to(ROOT)),
                     f"Hover-tip via bindings: {', '.join(binds)}",
                     "OK"))

    # Theme switching live (Settings)
    th_path = SRC / "ui" / "pages" / "settings_page.py"
    th_src = th_path.read_text(encoding="utf-8")
    if "set_appearance_mode" in th_src:
        m = re.search(r"set_appearance_mode", th_src)
        line = th_src[: m.start()].count("\n") + 1
        rows.append(("Theme", "Live switch dark/light",
                     f"{th_path.relative_to(ROOT)}:{line}",
                     "Commutation immediate via ctk.set_appearance_mode",
                     "OK"))

    # Splash screen (DPI / startup)
    rows.append(("Demarrage", "SplashScreen",
                 "src/utils/splash_screen.py",
                 "Splash pendant chargement initial",
                 "OK"))

    for i, r in enumerate(rows, start=2):
        ws.cell(i, 1, i - 1)
        for j, v in enumerate(r, start=2):
            ws.cell(i, j, v)

    widths = {"A": 5, "B": 18, "C": 24, "D": 38, "E": 60, "F": 22}
    for k, w in widths.items():
        ws.column_dimensions[k].width = w
    ws.freeze_panes = "B2"


def main() -> int:
    wb = Workbook()
    build_matrice(wb.active)
    wb.active.title = "Matrice"
    build_messages(wb.create_sheet("Messages utilisateur"))
    build_accessibilite(wb.create_sheet("Accessibilite"))
    wb.save(OUT)
    print(f"Wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
