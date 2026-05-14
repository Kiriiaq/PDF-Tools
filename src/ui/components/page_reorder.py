"""
Page reorder component for PDF Tools Pro.

Provides a drag-and-drop interactive widget that lets the user reorder PDF
pages. Each page is rendered as a "card" showing its original index and
(when PyMuPDF is available) a small rendered thumbnail. Cards can be
reordered by click-and-drag with mouse button 1, or by using the arrow
buttons on each card as an accessibility fallback.

Public API
----------
- ``PageReorderPanel(master, on_changed=callable)`` -> frame widget.
- ``panel.load_pdf(path)`` -> render thumbnails and reset the order.
- ``panel.clear()`` -> drop all children and the internal state.
- ``panel.get_new_order()`` -> list of 0-based original indices in the
  user-selected order. Returns ``[]`` when nothing is loaded.
- ``panel.get_page_count()`` -> number of pages currently managed.
"""

from collections.abc import Callable

import customtkinter as ctk

from ..theme import Theme, Themeable

try:
    import fitz  # type: ignore

    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False

try:
    from PIL import Image  # type: ignore

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class _PageCard(ctk.CTkFrame):
    """Single draggable page card inside :class:`PageReorderPanel`."""

    CARD_WIDTH = 110
    CARD_HEIGHT = 160

    def __init__(
        self, master, owner: "PageReorderPanel", original_index: int, thumbnail: ctk.CTkImage | None = None, **kwargs
    ):
        self.theme = Theme()
        self.colors = self.theme.colors
        self.owner = owner
        self.original_index = original_index  # 0-based, never changes

        super().__init__(
            master,
            width=self.CARD_WIDTH,
            height=self.CARD_HEIGHT,
            fg_color=self.colors.surface,
            corner_radius=8,
            border_width=1,
            border_color=self.colors.border,
            **kwargs,
        )
        self.pack_propagate(False)

        # Thumbnail (image or placeholder) ------------------------------
        if thumbnail is not None:
            thumb_label = ctk.CTkLabel(self, image=thumbnail, text="")
        else:
            thumb_label = ctk.CTkLabel(
                self,
                text=f"Page\n{original_index + 1}",
                font=("Segoe UI", 11, "bold"),
                text_color=self.colors.text_primary,
            )
        thumb_label.pack(pady=(6, 2), expand=True)

        # Caption with current order (updated by the owner on reorder) ---
        self.caption = ctk.CTkLabel(
            self,
            text=f"#{original_index + 1}",
            font=("Segoe UI", 10),
            text_color=self.colors.text_secondary,
        )
        self.caption.pack(pady=(0, 2))

        # Left/right move buttons (accessibility / reliability fallback) -
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=(0, 4))

        ctk.CTkButton(
            btn_row,
            text="<",
            width=28,
            height=22,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.primary,
            font=("Segoe UI", 10, "bold"),
            command=lambda: self.owner._move_card(self, delta=-1),
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            btn_row,
            text=">",
            width=28,
            height=22,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.primary,
            font=("Segoe UI", 10, "bold"),
            command=lambda: self.owner._move_card(self, delta=+1),
        ).pack(side="left", padx=2)

        # Wire drag-and-drop on the card AND every nested child so the
        # press always fires regardless of where the cursor lands. CTk
        # composite widgets wrap inner tk widgets (canvas, label) that
        # consume mouse events before the outer frame; we need to bind
        # on those too. We use a recursive helper that walks the
        # widget tree and adds the bindings with ``add="+"`` so we
        # never overwrite CTk's own internal bindings (notably the
        # button hover handlers on </> children).
        # T-008 fix: previous version only bound on (self, thumb_label,
        # self.caption) which missed the underlying _label inside CTk
        # composites -> drag never started when the user grabbed the
        # thumbnail or the caption text.
        def _bind_drag(w):
            try:
                w.bind("<ButtonPress-1>", self._on_press, add="+")
                w.bind("<B1-Motion>", self._on_motion, add="+")
                w.bind("<ButtonRelease-1>", self._on_release, add="+")
            except Exception:
                pass

        def _recurse(parent):
            _bind_drag(parent)
            # CTk composites expose ``_canvas`` (drawing surface) and/or
            # nested children. We descend on both so every visible
            # surface accepts the press.
            inner = getattr(parent, "_canvas", None)
            if inner is not None and inner is not parent:
                _bind_drag(inner)
            for child in parent.winfo_children():
                # Skip the </> action buttons -- their click is handled
                # by their own command= handler and we don't want a
                # phantom drag-press to interfere.
                if isinstance(child, ctk.CTkButton):
                    continue
                _recurse(child)

        # Bind on the card itself
        _bind_drag(self)
        # And on every visual child except the action buttons
        for child in (thumb_label, self.caption):
            _recurse(child)

        self._drag_start_x: int = 0
        self._dragging: bool = False

    # Drag handlers --------------------------------------------------------

    def _on_press(self, event) -> None:
        self._drag_start_x = event.x_root
        self._dragging = True
        # Visual feedback
        self.configure(border_color=self.colors.primary, border_width=2)

    def _on_motion(self, event) -> None:
        if not self._dragging:
            return
        dx = event.x_root - self._drag_start_x
        # Snap-step: each drag of (CARD_WIDTH + spacing) pixels moves one slot.
        step = self.CARD_WIDTH + 10
        if abs(dx) >= step:
            delta = 1 if dx > 0 else -1
            moved = self.owner._move_card(self, delta=delta)
            if moved:
                # Reset anchor so further motion continues to produce steps
                self._drag_start_x = event.x_root

    def _on_release(self, event) -> None:
        self._dragging = False
        self.configure(border_color=self.colors.border, border_width=1)


class PageReorderPanel(Themeable, ctk.CTkFrame):
    """Scrollable horizontal reorder panel. Themeable: live re-color.

    The canonical state is ``self._order`` — a list of ``original_index``
    values whose order reflects what the user currently sees. Cards are
    always repacked from left to right according to this list.
    """

    def __init__(self, master, on_changed: Callable[[list[int]], None] | None = None, **kwargs) -> None:
        self.theme = Theme()
        self.colors = self.theme.colors
        self.on_changed = on_changed

        super().__init__(
            master,
            fg_color=self.colors.bg_medium,
            corner_radius=8,
            border_width=1,
            border_color=self.colors.border,
            **kwargs,
        )

        # State (initialised BEFORE building widgets so methods called
        # during widget construction can safely read them).
        self._cards: list[_PageCard] = []  # keyed by original_index
        self._order: list[int] = []  # current visible order
        self._thumbnails: list[ctk.CTkImage | None] = []
        self._source_pdf: str | None = None

        self._create_widgets()

    def apply_theme(self) -> None:  # pragma: no cover -- no-op (dark only)
        """No-op since v1.0.x removed the light theme."""
        return None

    def _create_widgets(self) -> None:
        """Build the header + scrollable card area + empty-state label."""
        # Header ----------------------------------------------------------
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=(6, 2))

        self.title_label = ctk.CTkLabel(
            header,
            text="Glissez les pages pour les réordonner",
            font=("Segoe UI", 11, "bold"),
            text_color=self.colors.text_primary,
        )
        self.title_label.pack(side="left")

        # Audit RES-4 : text_color_disabled distinct pour que l'etat
        # desactive soit visuellement different du normal (cf. correctif
        # T-034/T-035). Sans cela, CTk applique un dim default mal lisible
        # sur le surface fonce.
        self.reset_btn = ctk.CTkButton(
            header,
            text="Réinitialiser",
            width=90,
            height=24,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            text_color=self.colors.text_primary,
            text_color_disabled=getattr(self.colors, "text_disabled", self.colors.text_secondary),
            font=("Segoe UI", 10),
            command=self.reset_order,
            state="disabled",
        )
        self.reset_btn.pack(side="right")

        # Scrollable horizontal container --------------------------------
        # CTkScrollableFrame supports orientation="horizontal" in recent CTk.
        self.card_area = ctk.CTkScrollableFrame(
            self,
            fg_color=self.colors.bg_dark,
            orientation="horizontal",
            height=200,
        )
        self.card_area.pack(fill="x", padx=8, pady=(0, 8))

        self.empty_label = ctk.CTkLabel(
            self.card_area,
            text="Aucun PDF chargé",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
        )
        self.empty_label.pack(pady=30)

    # Public API -----------------------------------------------------------

    def load_pdf(self, path: str, thumb_height: int = 120) -> int:
        """Render thumbnails for every page of the given PDF and reset order.

        Args:
            path: absolute path to a PDF file.
            thumb_height: target thumbnail height in pixels.

        Returns:
            The number of pages loaded. Returns ``0`` on failure.
        """
        self.clear()
        self._source_pdf = path

        page_count = 0
        thumbs: list[ctk.CTkImage | None] = []

        if FITZ_AVAILABLE and PIL_AVAILABLE:
            try:
                doc = fitz.open(path)
                page_count = doc.page_count
                for i in range(page_count):
                    page = doc[i]
                    # Scale to requested thumb height
                    zoom = thumb_height / max(page.rect.height, 1)
                    mat = fitz.Matrix(zoom, zoom)
                    pix = page.get_pixmap(matrix=mat)
                    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    ctk_img = ctk.CTkImage(
                        light_image=img,
                        dark_image=img,
                        size=(pix.width, pix.height),
                    )
                    thumbs.append(ctk_img)
                doc.close()
            except Exception:
                # Fall back to text-only cards if rendering fails
                page_count = 0
                thumbs = []

        if page_count == 0 and FITZ_AVAILABLE:
            # At least get the page count even if rendering fails
            try:
                doc = fitz.open(path)
                page_count = doc.page_count
                thumbs = [None] * page_count
                doc.close()
            except Exception:
                return 0

        self._thumbnails = thumbs
        self._order = list(range(page_count))
        self._rebuild_cards()
        self.reset_btn.configure(state="normal" if page_count else "disabled")
        return page_count

    def clear(self) -> None:
        """Drop all cards and reset state."""
        for card in self._cards:
            try:
                card.destroy()
            except Exception:
                pass
        self._cards = []
        self._order = []
        self._thumbnails = []
        self._source_pdf = None
        self.reset_btn.configure(state="disabled")

        for widget in self.card_area.winfo_children():
            widget.destroy()

        self.empty_label = ctk.CTkLabel(
            self.card_area,
            text="Aucun PDF charge",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
        )
        self.empty_label.pack(pady=30)

    def reset_order(self) -> None:
        """Restore the original page order."""
        if not self._cards:
            return
        self._order = sorted(range(len(self._cards)))
        self._repack()
        self._notify_changed()

    def get_new_order(self) -> list[int]:
        """Return the user-chosen order (list of 0-based original indices)."""
        return list(self._order)

    def get_page_count(self) -> int:
        return len(self._cards)

    # Internal helpers -----------------------------------------------------

    def _rebuild_cards(self) -> None:
        """Create fresh cards for the currently loaded PDF."""
        # Remove any placeholder / previous cards
        for widget in self.card_area.winfo_children():
            widget.destroy()
        self._cards = []

        for idx in range(len(self._order)):
            thumb = self._thumbnails[idx] if idx < len(self._thumbnails) else None
            card = _PageCard(self.card_area, owner=self, original_index=idx, thumbnail=thumb)
            self._cards.append(card)

        self._repack()

    def _repack(self) -> None:
        """Repack all cards left-to-right according to self._order."""
        for card in self._cards:
            card.pack_forget()
        for position, orig_idx in enumerate(self._order):
            card = self._cards[orig_idx]
            card.pack(side="left", padx=5, pady=8)
            card.caption.configure(text=f"Pos. {position + 1}  (orig. #{orig_idx + 1})")

    def _move_card(self, card: _PageCard, delta: int) -> bool:
        """Move ``card`` by ``delta`` slots (negative = left, positive = right).

        Returns True if a move actually happened.
        """
        if card not in self._cards or delta == 0:
            return False
        current_pos = self._order.index(card.original_index)
        target_pos = current_pos + delta
        if target_pos < 0 or target_pos >= len(self._order):
            return False
        self._order.pop(current_pos)
        self._order.insert(target_pos, card.original_index)
        self._repack()
        self._notify_changed()
        return True

    def _notify_changed(self) -> None:
        if self.on_changed:
            try:
                self.on_changed(list(self._order))
            except Exception:
                pass
