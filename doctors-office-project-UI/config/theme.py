# config/theme.py
import platform


def _get_system_font() -> str:
    """Devuelve una fuente nativa limpia según el sistema operativo."""
    os_name = platform.system()
    if os_name == "Windows":
        return "Segoe UI"
    if os_name == "Darwin":
        return "Helvetica Neue"
    return "Ubuntu"


FONT_FAMILY = _get_system_font()

COLORS = {
    # Paleta principal
    "primary": "#4169e1",        # Azul Rey Principal (Botones, foco)
    "primary_light": "#a3cfff",  # Azul Cielo Complementario (Fondos ligeros, highlights)
    "primary_dark": "#27408b",   # Azul Marino Profundo (Títulos, hover, alto contraste)

    # Neutros y UI
    "white": "#ffffff",          # Tarjetas, inputs, texto sobre oscuro
    "bg_body": "#f8fafc",        # Fondo general sutil
    "border": "#e2e8f0",         # Bordes generales
    "text_secondary": "#64748b", # Texto secundario y placeholders
    "text_main": "#1a1e2e",      # Texto principal profundo

    # Estados de feedback
    "error": "#dc2626",
    "success": "#16a34a",
    "warning": "#d97706",
}

FONTS = {
    "brand_title": (FONT_FAMILY, 26, "bold"),
    "title": (FONT_FAMILY, 24, "bold"),
    "section_title": (FONT_FAMILY, 18, "bold"),
    "subtitle": (FONT_FAMILY, 13),
    "label": (FONT_FAMILY, 12, "bold"),
    "input": (FONT_FAMILY, 13),
    "button": (FONT_FAMILY, 13, "bold"),
    "small": (FONT_FAMILY, 12),
    "small_bold": (FONT_FAMILY, 12, "bold"),
    "tiny_bold": (FONT_FAMILY, 11, "bold"),
}

RADIUS = {
    "sm": 6,
    "md": 8,
    "lg": 16,
    "xl": 24,
}
