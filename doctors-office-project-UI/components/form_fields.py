# components/form_fields.py
import customtkinter as ctk
from config.theme import COLORS, FONTS, RADIUS


class InputField(ctk.CTkFrame):
    """Campo de texto reutilizable con etiqueta superior."""

    def __init__(self, master, label: str, placeholder: str = "", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        ctk.CTkLabel(
            self,
            text=label,
            font=FONTS["label"],
            text_color=COLORS["text_main"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            height=42,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_main"],
            placeholder_text_color=COLORS["text_secondary"],
            font=FONTS["input"],
        )
        self.entry.pack(fill="x")

    def get(self) -> str:
        return self.entry.get().strip()

    def set(self, value: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, value)

    def clear(self) -> None:
        self.entry.delete(0, "end")


class PasswordField(ctk.CTkFrame):
    """Campo de contraseña reutilizable con botón interno Ver / Ocultar."""

    def __init__(self, master, label: str, placeholder: str = "••••••••", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        ctk.CTkLabel(
            self,
            text=label,
            font=FONTS["label"],
            text_color=COLORS["text_main"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        wrapper = ctk.CTkFrame(
            self,
            height=42,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
        )
        wrapper.pack(fill="x")
        wrapper.pack_propagate(False)

        self.entry = ctk.CTkEntry(
            wrapper,
            placeholder_text=placeholder,
            show="•",
            fg_color="transparent",
            border_width=0,
            text_color=COLORS["text_main"],
            placeholder_text_color=COLORS["text_secondary"],
            font=FONTS["input"],
        )
        self.entry.pack(side="left", fill="both", expand=True, padx=(10, 0))

        self._toggle_btn = ctk.CTkButton(
            wrapper,
            text="Ver",
            width=54,
            height=28,
            corner_radius=RADIUS["sm"],
            fg_color="transparent",
            hover_color=COLORS["bg_body"],
            text_color=COLORS["text_secondary"],
            font=FONTS["tiny_bold"],
            command=self._toggle_visibility,
        )
        self._toggle_btn.pack(side="right", padx=6)

    def _toggle_visibility(self) -> None:
        if self.entry.cget("show") == "•":
            self.entry.configure(show="")
            self._toggle_btn.configure(text="Ocultar")
        else:
            self.entry.configure(show="•")
            self._toggle_btn.configure(text="Ver")

    def get(self) -> str:
        return self.entry.get().strip()

    def clear(self) -> None:
        self.entry.delete(0, "end")
