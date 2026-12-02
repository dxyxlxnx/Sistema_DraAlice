# components/icons.py
"""
Generador ligero de íconos nítidos usando Pillow + CTkImage.
Evita problemas de fuentes/emojis de Tk en Linux y Windows, manteniendo
consistencia visual y alineación exacta en botones.
"""
import math
from functools import lru_cache
import customtkinter as ctk
from PIL import Image, ImageDraw

from config.settings import ASSETS_DIR


def _new_canvas(scale: int = 4, size: int = 20):
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    return img, draw, s, scale


def _draw_icon(name: str, color: str, size: int = 20) -> Image.Image:
    scale = 4
    img, d, s, sc = _new_canvas(scale, size)
    w = max(2, int(1.8 * sc))
    p = int(2.5 * sc)  # padding

    if name == "menu":
        for y_ratio in (0.28, 0.50, 0.72):
            y = int(s * y_ratio)
            d.line([(p, y), (s - p, y)], fill=color, width=w)

    elif name == "collapse":
        # Flecha doble hacia la izquierda «
        cy = s // 2
        for offset in (0.38, 0.62):
            x = int(s * offset)
            dx = int(s * 0.16)
            dy = int(s * 0.22)
            d.line([(x + dx, cy - dy), (x, cy), (x + dx, cy + dy)], fill=color, width=w)

    elif name == "dashboard":
        gap = int(1.8 * sc)
        mid = s // 2
        r = int(1.5 * sc)
        d.rounded_rectangle([p, p, mid - gap // 2, mid - gap // 2], radius=r, outline=color, width=w)
        d.rounded_rectangle([mid + gap // 2, p, s - p, mid - gap // 2], radius=r, outline=color, width=w)
        d.rounded_rectangle([p, mid + gap // 2, mid - gap // 2, s - p], radius=r, outline=color, width=w)
        d.rounded_rectangle([mid + gap // 2, mid + gap // 2, s - p, s - p], radius=r, outline=color, width=w)

    elif name == "patients":
        cx = s // 2
        r_head = int(s * 0.16)
        cy_head = int(s * 0.30)
        d.ellipse([cx - r_head, cy_head - r_head, cx + r_head, cy_head + r_head], outline=color, width=w)
        d.arc([p + sc, int(s * 0.54), s - p - sc, int(s * 1.08)], start=180, end=360, fill=color, width=w)

    elif name == "appointments":
        top = int(s * 0.24)
        d.rounded_rectangle([p, top, s - p, s - p], radius=int(2 * sc), outline=color, width=w)
        d.line([(p, int(s * 0.44)), (s - p, int(s * 0.44))], fill=color, width=w)
        for x_ratio in (0.33, 0.67):
            x = int(s * x_ratio)
            d.line([(x, int(s * 0.14)), (x, top + sc)], fill=color, width=w)

    elif name == "clinical_history":
        d.rounded_rectangle([p + sc, p, s - p - sc, s - p], radius=int(2 * sc), outline=color, width=w)
        for y_ratio in (0.36, 0.54, 0.72):
            y = int(s * y_ratio)
            d.line([(p + 3 * sc, y), (s - p - 3 * sc, y)], fill=color, width=w)

    elif name == "xray":
        d.rounded_rectangle([p, p, s - p, s - p], radius=int(2 * sc), outline=color, width=w)
        cx, cy = s // 2, s // 2
        arm = int(s * 0.22)
        d.line([(cx, cy - arm), (cx, cy + arm)], fill=color, width=w)
        d.line([(cx - arm, cy), (cx + arm, cy)], fill=color, width=w)

    elif name == "chatbot":
        d.rounded_rectangle([p, p + sc, s - p, int(s * 0.72)], radius=int(3 * sc), outline=color, width=w)
        d.polygon(
            [(int(s * 0.28), int(s * 0.72)), (int(s * 0.22), s - p), (int(s * 0.46), int(s * 0.72))],
            fill=color,
        )
        cy = int(s * 0.43)
        dot_r = max(2, int(1.1 * sc))
        for x_ratio in (0.35, 0.50, 0.65):
            cx = int(s * x_ratio)
            d.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=color)

    elif name == "users":
        # Dos siluetas simples
        cx1 = int(s * 0.40)
        r1 = int(s * 0.13)
        d.ellipse([cx1 - r1, int(s * 0.22), cx1 + r1, int(s * 0.22) + 2 * r1], outline=color, width=w)
        d.arc([p, int(s * 0.54), int(s * 0.68), int(s * 1.05)], start=180, end=360, fill=color, width=w)
        cx2 = int(s * 0.70)
        r2 = int(s * 0.10)
        d.ellipse([cx2 - r2, int(s * 0.28), cx2 + r2, int(s * 0.28) + 2 * r2], outline=color, width=w)
        d.arc([int(s * 0.52), int(s * 0.58), s - p, int(s * 0.98)], start=200, end=360, fill=color, width=w)

    elif name == "settings":
        cx, cy = s // 2, s // 2
        r_out = int(s * 0.30)
        r_in = int(s * 0.13)
        d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], outline=color, width=w)
        d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=color, width=w)
        for deg in range(0, 360, 45):
            rad = math.radians(deg)
            x1 = cx + int(math.cos(rad) * (r_out - sc * 0.3))
            y1 = cy + int(math.sin(rad) * (r_out - sc * 0.3))
            x2 = cx + int(math.cos(rad) * (r_out + 2.0 * sc))
            y2 = cy + int(math.sin(rad) * (r_out + 2.0 * sc))
            d.line([(x1, y1), (x2, y2)], fill=color, width=w)

    elif name == "logout":
        # Marco de puerta a la izquierda + flecha saliendo a la derecha
        d.line([(int(s * 0.52), p), (p, p), (p, s - p), (int(s * 0.52), s - p)], fill=color, width=w)
        cy = s // 2
        d.line([(int(s * 0.38), cy), (s - p, cy)], fill=color, width=w)
        ah = int(s * 0.16)
        d.line([(s - p - ah, cy - ah), (s - p, cy), (s - p - ah, cy + ah)], fill=color, width=w)

    else:
        d.ellipse([p, p, s - p, s - p], outline=color, width=w)

    return img.resize((size, size), Image.Resampling.LANCZOS)


@lru_cache(maxsize=64)
def get_icon(name: str, color: str = "#ffffff", size: int = 20) -> ctk.CTkImage:
    """
    Devuelve un CTkImage cacheado. Si existe un archivo PNG en assets/icons/<name>.png,
    lo carga; de lo contrario dibuja el ícono vectorial nítido con Pillow.
    """
    custom_path = ASSETS_DIR / "icons" / f"{name}.png"
    if custom_path.exists():
        pil_img = Image.open(custom_path).convert("RGBA")
    else:
        pil_img = _draw_icon(name, color=color, size=size)
    return ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(size, size))
