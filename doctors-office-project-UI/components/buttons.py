# components/buttons.py
import customtkinter as ctk
from config.theme import COLORS, FONTS, RADIUS


class PrimaryButton(ctk.CTkButton):
    """Botón principal con los estilos del consultorio."""

    def __init__(self, master, text: str, command=None, height: int = 42, **kwargs):
        super().__init__(
            master,
            text=text,
            height=height,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_dark"],
            text_color=COLORS["white"],
            font=FONTS["button"],
            command=command,
            **kwargs,
        )


class LinkButton(ctk.CTkButton):
    """Botón estilo enlace sin fondo."""

    def __init__(self, master, text: str, command=None, **kwargs):
        super().__init__(
            master,
            text=text,
            font=FONTS["small_bold"],
            fg_color="transparent",
            hover_color=COLORS["bg_body"],
            text_color=COLORS["primary"],
            width=10,
            command=command,
            **kwargs,
        )
