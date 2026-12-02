# components/select_field.py
from typing import Callable, Optional
import customtkinter as ctk

from config.theme import COLORS, FONTS, RADIUS


class _SelectPopup(ctk.CTkToplevel):
    """Lista desplegable flotante 100% CustomTkinter (con scroll, sin fallos de tk.Menu en Linux)."""

    def __init__(
        self,
        anchor_widget,
        values: list[str],
        current: str,
        on_select: Callable[[str], None],
        width: int,
    ):
        super().__init__(anchor_widget)
        self.on_select = on_select
        self.overrideredirect(True)
        self.configure(fg_color=COLORS["white"])
        self.transient(anchor_widget.winfo_toplevel())

        max_visible = min(len(values), 6)
        popup_height = max(56, max_visible * 38 + 16)
        popup_width = max(width, 200)

        try:
            x = anchor_widget.winfo_rootx()
            y = anchor_widget.winfo_rooty() + anchor_widget.winfo_height() + 2
            self.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        except Exception:
            self.geometry(f"{popup_width}x{popup_height}")

        frame = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color=COLORS["primary"],
        )
        frame.pack(fill="both", expand=True)

        scroll = ctk.CTkScrollableFrame(
            frame,
            fg_color="transparent",
            corner_radius=0,
        )
        scroll.pack(fill="both", expand=True, padx=4, pady=4)

        for val in values:
            is_selected = val == current
            ctk.CTkButton(
                scroll,
                text=val,
                height=34,
                anchor="w",
                corner_radius=RADIUS["sm"],
                fg_color=COLORS["primary"] if is_selected else "transparent",
                hover_color=COLORS["primary_dark"] if is_selected else "#dbeafe",
                text_color=COLORS["white"] if is_selected else COLORS["text_main"],
                font=FONTS["small_bold"] if is_selected else FONTS["small"],
                command=lambda v=val: self._pick(v),
            ).pack(fill="x", pady=1)

        self.lift()
        self.focus_force()
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<FocusOut>", self._on_focus_out)

    def _on_focus_out(self, _event=None):
        self.after(120, self._close_if_unfocused)

    def _close_if_unfocused(self):
        try:
            if not self.winfo_exists():
                return
            focused = self.focus_get()
            if focused is None or focused.winfo_toplevel() != self:
                self.destroy()
        except Exception:
            pass

    def _pick(self, value: str):
        self.on_select(value)
        self.destroy()


class SelectField(ctk.CTkFrame):
    """
    Selector desplegable reutilizable 100% CustomTkinter.
    Reemplaza a CTkOptionMenu evitando desbordamientos y cierres prematuros en Linux/X11.
    """

    def __init__(
        self,
        master,
        values: list[str],
        label: Optional[str] = None,
        command: Optional[Callable[[str], None]] = None,
        height: int = 42,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._values = list(values) if values else [""]
        self._current = self._values[0]
        self._command = command
        self._popup: Optional[_SelectPopup] = None

        if label:
            ctk.CTkLabel(
                self,
                text=label,
                font=FONTS["label"],
                text_color=COLORS["text_main"],
                anchor="w",
            ).pack(fill="x", pady=(0, 6))

        self.btn = ctk.CTkButton(
            self,
            text=f"{self._current}   ▾",
            height=height,
            anchor="w",
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            hover_color="#eff6ff",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text_main"],
            font=FONTS["input"],
            command=self._toggle_popup,
        )
        self.btn.pack(fill="x")

    def _toggle_popup(self):
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.destroy()
            self._popup = None
            return

        self.btn.update_idletasks()
        self._popup = _SelectPopup(
            anchor_widget=self.btn,
            values=self._values,
            current=self._current,
            on_select=self._on_selected,
            width=self.btn.winfo_width(),
        )

    def _on_selected(self, value: str):
        self.set(value)
        if self._command:
            self._command(value)

    def get(self) -> str:
        return self._current

    def set(self, value: str) -> None:
        self._current = value
        self.btn.configure(text=f"{self._current}   ▾")

    def configure_values(self, values: list[str]):
        self._values = list(values) if values else [""]
        if self._current not in self._values:
            self.set(self._values[0])
