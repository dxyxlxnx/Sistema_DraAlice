# components/date_picker.py
import calendar
from datetime import date, datetime
from typing import Callable, Optional
import customtkinter as ctk

from components.icons import get_icon
from config.theme import COLORS, FONTS, RADIUS


MONTH_NAMES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]
MONTH_SHORT = [
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
]
DAY_HEADERS = ["Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do"]


def parse_date(date_str: str) -> Optional[date]:
    """Parsea DD/MM/AAAA a datetime.date si es válida."""
    text = (date_str or "").strip()
    if not text:
        return None
    try:
        return datetime.strptime(text, "%d/%m/%Y").date()
    except ValueError:
        return None


def calculate_age(birth_date_str: str, reference_date: Optional[date] = None) -> Optional[int]:
    """Calcula la edad exacta en años a partir de DD/MM/AAAA."""
    born = parse_date(birth_date_str)
    if born is None:
        return None
    today = reference_date or date.today()
    if born > today:
        return None
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return max(0, age)


class _CalendarPopup(ctk.CTkToplevel):
    """
    Ventana flotante compacta con 3 vistas internas (sin menús nativos Tk desbordados):
    - Vista de días (por defecto)
    - Selector interno de meses (cuadrícula 3x4)
    - Selector interno de años (cuadrícula 4 columnas con scroll)
    """

    def __init__(
        self,
        master,
        initial_date: Optional[date],
        on_pick: Callable[[date], None],
        max_date: Optional[date] = None,
        min_year: int = 1920,
        max_year: Optional[int] = None,
    ):
        super().__init__(master)
        self.on_pick = on_pick
        self.max_date = max_date
        today = date.today()
        self.selected = initial_date or today
        self.view_year = min(max(self.selected.year, min_year), max_year or today.year)
        self.view_month = self.selected.month
        self.min_year = min_year
        self.max_year = max_year or today.year
        self.view_mode = "days"  # "days" | "months" | "years"

        self.title("Seleccionar fecha")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["white"])
        self.transient(master.winfo_toplevel())

        try:
            x = master.winfo_rootx()
            y = master.winfo_rooty() + master.winfo_height() + 4
            self.geometry(f"312x320+{x}+{y}")
        except Exception:
            self.geometry("312x320")

        self._build_ui()
        self._render_body()
        self.lift()
        self.focus_force()

    def _build_ui(self):
        self.container = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.container.pack(fill="both", expand=True, padx=6, pady=6)

        # Barra superior: < | Mes ▾ | Año ▾ | >
        nav = ctk.CTkFrame(self.container, fg_color="transparent")
        nav.pack(fill="x", padx=8, pady=(8, 6))

        ctk.CTkButton(
            nav,
            text="<",
            width=30,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["bg_body"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            font=FONTS["label"],
            command=self._prev_month,
        ).pack(side="left")

        center_nav = ctk.CTkFrame(nav, fg_color="transparent")
        center_nav.pack(side="left", fill="x", expand=True, padx=6)

        self.month_btn = ctk.CTkButton(
            center_nav,
            text="",
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["bg_body"],
            hover_color="#dbeafe",
            text_color=COLORS["primary_dark"],
            font=FONTS["small_bold"],
            command=self._toggle_months_view,
        )
        self.month_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.year_btn = ctk.CTkButton(
            center_nav,
            text="",
            width=76,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["bg_body"],
            hover_color="#dbeafe",
            text_color=COLORS["primary_dark"],
            font=FONTS["small_bold"],
            command=self._toggle_years_view,
        )
        self.year_btn.pack(side="right")

        ctk.CTkButton(
            nav,
            text=">",
            width=30,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["bg_body"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            font=FONTS["label"],
            command=self._next_month,
        ).pack(side="right")

        # Contenedor dinámico del cuerpo (días / meses / años)
        self.body = ctk.CTkFrame(self.container, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=8, pady=(2, 8))

    def _update_nav_labels(self):
        self.month_btn.configure(
            text=f"{MONTH_NAMES[self.view_month - 1]} ▾",
            fg_color="#dbeafe" if self.view_mode == "months" else COLORS["bg_body"],
        )
        self.year_btn.configure(
            text=f"{self.view_year} ▾",
            fg_color="#dbeafe" if self.view_mode == "years" else COLORS["bg_body"],
        )

    def _clear_body(self):
        for child in self.body.winfo_children():
            child.destroy()

    def _render_body(self):
        self._update_nav_labels()
        self._clear_body()

        if self.view_mode == "months":
            self._render_months_grid()
        elif self.view_mode == "years":
            self._render_years_grid()
        else:
            self._render_days_grid()

    def _render_days_grid(self):
        days_hdr = ctk.CTkFrame(self.body, fg_color="transparent")
        days_hdr.pack(fill="x", pady=(0, 4))
        for col, d_name in enumerate(DAY_HEADERS):
            days_hdr.grid_columnconfigure(col, weight=1, uniform="cal_h")
            ctk.CTkLabel(
                days_hdr,
                text=d_name,
                font=FONTS["tiny_bold"],
                text_color=COLORS["text_secondary"],
            ).grid(row=0, column=col, sticky="ew")

        grid = ctk.CTkFrame(self.body, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        for col in range(7):
            grid.grid_columnconfigure(col, weight=1, uniform="cal_d")

        cal = calendar.Calendar(firstweekday=0)
        weeks = cal.monthdayscalendar(self.view_year, self.view_month)

        for r, week in enumerate(weeks):
            for c, day in enumerate(week):
                if day == 0:
                    continue
                current = date(self.view_year, self.view_month, day)
                is_disabled = self.max_date is not None and current > self.max_date
                is_selected = current == self.selected

                btn = ctk.CTkButton(
                    grid,
                    text=str(day),
                    width=32,
                    height=30,
                    corner_radius=RADIUS["sm"],
                    fg_color=COLORS["primary"] if is_selected else "transparent",
                    hover_color=COLORS["primary_dark"] if is_selected else "#dbeafe",
                    text_color=COLORS["white"] if is_selected else (
                        COLORS["border"] if is_disabled else COLORS["text_main"]
                    ),
                    font=FONTS["small_bold"] if is_selected else FONTS["small"],
                    state="disabled" if is_disabled else "normal",
                    command=lambda d=current: self._pick(d),
                )
                btn.grid(row=r, column=c, padx=1, pady=1, sticky="nsew")

    def _render_months_grid(self):
        grid = ctk.CTkFrame(self.body, fg_color="transparent")
        grid.pack(fill="both", expand=True, pady=6)
        for col in range(3):
            grid.grid_columnconfigure(col, weight=1, uniform="cal_m")

        for idx, short_name in enumerate(MONTH_SHORT, start=1):
            r, c = divmod(idx - 1, 3)
            is_current = idx == self.view_month
            ctk.CTkButton(
                grid,
                text=short_name,
                height=42,
                corner_radius=RADIUS["sm"],
                fg_color=COLORS["primary"] if is_current else COLORS["bg_body"],
                hover_color=COLORS["primary_dark"] if is_current else "#dbeafe",
                text_color=COLORS["white"] if is_current else COLORS["text_main"],
                font=FONTS["small_bold"] if is_current else FONTS["small"],
                command=lambda m=idx: self._select_month(m),
            ).grid(row=r, column=c, padx=4, pady=4, sticky="nsew")

    def _render_years_grid(self):
        scroll = ctk.CTkScrollableFrame(
            self.body,
            fg_color=COLORS["bg_body"],
            corner_radius=RADIUS["sm"],
        )
        scroll.pack(fill="both", expand=True)
        for col in range(4):
            scroll.grid_columnconfigure(col, weight=1, uniform="cal_y")

        years = list(range(self.max_year, self.min_year - 1, -1))
        for idx, y in enumerate(years):
            r, c = divmod(idx, 4)
            is_current = y == self.view_year
            ctk.CTkButton(
                scroll,
                text=str(y),
                height=32,
                corner_radius=RADIUS["sm"],
                fg_color=COLORS["primary"] if is_current else COLORS["white"],
                hover_color=COLORS["primary_dark"] if is_current else "#dbeafe",
                text_color=COLORS["white"] if is_current else COLORS["text_main"],
                font=FONTS["small_bold"] if is_current else FONTS["small"],
                command=lambda yr=y: self._select_year(yr),
            ).grid(row=r, column=c, padx=3, pady=3, sticky="nsew")

    def _toggle_months_view(self):
        self.view_mode = "days" if self.view_mode == "months" else "months"
        self._render_body()

    def _toggle_years_view(self):
        self.view_mode = "days" if self.view_mode == "years" else "years"
        self._render_body()

    def _select_month(self, month: int):
        self.view_month = month
        self.view_mode = "days"
        self._render_body()

    def _select_year(self, year: int):
        self.view_year = year
        self.view_mode = "days"
        self._render_body()

    def _prev_month(self):
        if self.view_month == 1:
            if self.view_year > self.min_year:
                self.view_month = 12
                self.view_year -= 1
        else:
            self.view_month -= 1
        self.view_mode = "days"
        self._render_body()

    def _next_month(self):
        if self.view_month == 12:
            if self.view_year < self.max_year:
                self.view_month = 1
                self.view_year += 1
        else:
            self.view_month += 1
        self.view_mode = "days"
        self._render_body()

    def _pick(self, picked: date):
        self.on_pick(picked)
        self.destroy()


class DatePickerField(ctk.CTkFrame):
    """
    Campo de fecha con botón de calendario desplegable.
    Al seleccionar una fecha (o escribir DD/MM/AAAA), ejecuta `on_date_selected(date_str, age)`.
    """

    def __init__(
        self,
        master,
        label: str,
        placeholder: str = "DD/MM/AAAA",
        on_date_selected: Optional[Callable[[str, Optional[int]], None]] = None,
        allow_future: bool = False,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_date_selected = on_date_selected
        self.allow_future = allow_future
        self._popup: Optional[_CalendarPopup] = None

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
            fg_color="transparent",
            border_width=0,
            text_color=COLORS["text_main"],
            placeholder_text_color=COLORS["text_secondary"],
            font=FONTS["input"],
        )
        self.entry.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.entry.bind("<Button-1>", lambda _e: self.open_calendar())
        self.entry.bind("<FocusOut>", lambda _e: self._notify_from_text())

        cal_icon = get_icon("appointments", color=COLORS["primary_dark"], size=18)
        self.cal_btn = ctk.CTkButton(
            wrapper,
            text="",
            image=cal_icon,
            width=36,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["bg_body"],
            hover_color="#dbeafe",
            command=self.open_calendar,
        )
        self.cal_btn.pack(side="right", padx=5)

    def open_calendar(self):
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.lift()
            return

        current_val = parse_date(self.get())
        max_date = None if self.allow_future else date.today()
        max_year = date.today().year + 5 if self.allow_future else date.today().year

        self._popup = _CalendarPopup(
            master=self,
            initial_date=current_val,
            on_pick=self._on_calendar_pick,
            max_date=max_date,
            max_year=max_year,
        )

    def _on_calendar_pick(self, picked: date):
        formatted = picked.strftime("%d/%m/%Y")
        self.set(formatted)
        if self.on_date_selected:
            self.on_date_selected(formatted, calculate_age(formatted))

    def _notify_from_text(self):
        val = self.get()
        age = calculate_age(val)
        if age is not None and self.on_date_selected:
            self.on_date_selected(val, age)

    def get(self) -> str:
        return self.entry.get().strip()

    def set(self, value: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, value)
