# views/dashboard_view.py
from datetime import datetime
from typing import Callable
import customtkinter as ctk

from components import PrimaryButton
from config.theme import COLORS, FONTS, RADIUS
from services.appointment_service import AppointmentService
from services.image_service import ImageService
from services.patient_service import PatientService
from services.user_service import UserService


STATUS_STYLES = {
    "ACTIVO": ("#dcfce7", COLORS["success"]),
    "RECUPERADO": ("#dbeafe", COLORS["primary_dark"]),
    "DESHABILITADO": ("#f1f5f9", COLORS["text_secondary"]),
}

URGENCY_STYLES = {
    "high": ("#fee2e2", "#b91c1c"),
    "medium": ("#fef3c7", "#92400e"),
    "low": ("#dbeafe", COLORS["primary_dark"]),
}


class DashboardView(ctk.CTkScrollableFrame):
    """
    Panel de Inicio (Dashboard) conectado en vivo a todos los servicios del sistema:
    - Saludo con fecha y estado local/offline.
    - 4 tarjetas KPI con métricas reales (pacientes, citas, consultas y placas Rx).
    - Accesos rápidos a los módulos principales (respetando permisos/rol).
    - Resumen de recordatorios de próximas citas + pacientes recientes.
    """

    def __init__(self, master, user: dict, on_navigate: Callable[[str], None]):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        self.user = user or {}
        self.on_navigate = on_navigate

        self._build_header()
        self._build_kpi_cards()
        self._build_quick_actions()
        self._build_pathology_metrics()
        self._build_overview_columns()

    # ------------------------------------------------------------------
    # ENCABEZADO DE BIENVENIDA
    # ------------------------------------------------------------------
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(24, 16))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)

        name = self.user.get("name", "USUARIO")
        ctk.CTkLabel(
            left,
            text=f"Bienvenido(a), {name}",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        today_str = datetime.now().strftime("%d/%m/%Y")
        role = self.user.get("role", "")
        ctk.CTkLabel(
            left,
            text=f"Resumen general del consultorio de neumonología  •  {role}  •  Fecha: {today_str}",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        # Insignia de operación local / offline
        badge = ctk.CTkFrame(
            header,
            fg_color="#dcfce7",
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color="#86efac",
        )
        badge.pack(side="right", padx=(12, 0))
        ctk.CTkLabel(
            badge,
            text="● OPERACIÓN LOCAL ACTIVA",
            font=FONTS["tiny_bold"],
            text_color=COLORS["success"],
        ).pack(padx=12, pady=6)

    # ------------------------------------------------------------------
    # 4 TARJETAS KPI EN VIVO
    # ------------------------------------------------------------------
    def _build_kpi_cards(self):
        patients = PatientService.list_patients()
        active_patients = sum(1 for p in patients if p["status"] == "ACTIVO")
        total_consults = sum(len(p.get("consultations", [])) for p in patients)

        today_str = datetime.now().strftime("%d/%m/%Y")
        today_apps = AppointmentService.list_by_date(today_str)
        reminders = AppointmentService.get_reminders()

        images = ImageService.list_images()
        total_kb = round(sum(r.get("sizeKb", 0.0) for r in images), 1)

        kpis = [
            ("Pacientes Activos", str(active_patients), f"De {len(patients)} expedientes totales", COLORS["primary"]),
            ("Citas de Hoy", str(len(today_apps)), f"{len(reminders)} recordatorio(s) en 30 días", COLORS["success"]),
            ("Consultas Clínicas", str(total_consults), "Valoraciones y controles registrados", COLORS["primary_dark"]),
            ("Placas Rx Optimizadas", str(len(images)), f"{total_kb} KB totales en formato ligero", "#0284c7"),
        ]

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x", padx=32, pady=(0, 18))
        for col in range(4):
            grid.grid_columnconfigure(col, weight=1, uniform="kpi")

        for idx, (title, value, sub, accent) in enumerate(kpis):
            pad_x = (0, 8) if idx == 0 else ((8, 0) if idx == 3 else (4, 4))
            card = ctk.CTkFrame(
                grid,
                fg_color=COLORS["white"],
                corner_radius=RADIUS["lg"],
                border_width=1,
                border_color=COLORS["border"],
            )
            card.grid(row=0, column=idx, sticky="nsew", padx=pad_x)

            # Línea de acento superior
            ctk.CTkFrame(card, height=4, fg_color=accent, corner_radius=2).pack(fill="x", padx=16, pady=(12, 8))

            ctk.CTkLabel(
                card,
                text=title,
                font=FONTS["small_bold"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).pack(fill="x", padx=16)

            ctk.CTkLabel(
                card,
                text=value,
                font=(FONTS["title"][0], 28, "bold"),
                text_color=COLORS["primary_dark"],
                anchor="w",
            ).pack(fill="x", padx=16, pady=(2, 2))

            ctk.CTkLabel(
                card,
                text=sub,
                font=FONTS["tiny_bold"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).pack(fill="x", padx=16, pady=(0, 14))

    # ------------------------------------------------------------------
    # ACCESOS RÁPIDOS A LOS MÓDULOS
    # ------------------------------------------------------------------
    def _build_quick_actions(self):
        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", padx=32, pady=(0, 18))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=14)

        ctk.CTkLabel(
            inner,
            text="Accesos Rápidos",
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack(fill="x")

        actions = [
            ("+ Nueva Consulta / Control", "consultations", True),
            ("Historias Clínicas", "clinical_history", False),
            ("Control de Citas", "appointments", False),
            ("Visor de Rx", "xray", False),
        ]
        if UserService.can_manage_users(self.user):
            actions.append(("Usuarios y Permisos", "users", False))

        for label, target, is_primary in actions:
            if is_primary:
                PrimaryButton(
                    row,
                    text=label,
                    height=38,
                    command=lambda t=target: self.on_navigate(t),
                ).pack(side="left", padx=(0, 10))
            else:
                ctk.CTkButton(
                    row,
                    text=label,
                    height=38,
                    corner_radius=RADIUS["md"],
                    fg_color=COLORS["bg_body"],
                    hover_color="#dbeafe",
                    text_color=COLORS["primary_dark"],
                    border_width=1,
                    border_color=COLORS["border"],
                    font=FONTS["small_bold"],
                    command=lambda t=target: self.on_navigate(t),
                ).pack(side="left", padx=(0, 10))

    # ------------------------------------------------------------------
    # MÉTRICAS DE FRECUENCIA DE ENFERMEDADES (MORBILIDAD)
    # ------------------------------------------------------------------
    def _build_pathology_metrics(self):
        freqs = PatientService.get_pathology_frequencies()
        total_patients = len(PatientService.list_patients())

        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", padx=32, pady=(0, 18))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=16)

        hdr = ctk.CTkFrame(inner, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            hdr,
            text="Frecuencia de Patologías Respiratorias (Morbilidad)",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            hdr,
            text=f"Base analizada: {total_patients} paciente(s)",
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
        ).pack(side="right")

        if not freqs:
            ctk.CTkLabel(
                inner,
                text="Sin datos suficientes para calcular frecuencias.",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
            ).pack(anchor="w")
            return

        bar_colors = [
            COLORS["primary"],
            COLORS["primary_dark"],
            "#0284c7",
            COLORS["success"],
            "#d97706",
            "#7c3aed",
            "#dc2626",
        ]

        grid = ctk.CTkFrame(inner, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="pat_m")
        grid.grid_columnconfigure(1, weight=1, uniform="pat_m")

        for idx, item in enumerate(freqs):
            r, c = divmod(idx, 2)
            pad_x = (0, 14) if c == 0 else (14, 0)
            color = bar_colors[idx % len(bar_colors)]

            cell = ctk.CTkFrame(grid, fg_color="transparent")
            cell.grid(row=r, column=c, sticky="ew", padx=pad_x, pady=(0, 10))

            top = ctk.CTkFrame(cell, fg_color="transparent")
            top.pack(fill="x", pady=(0, 4))

            ctk.CTkLabel(
                top,
                text=item["pathology"],
                font=FONTS["small_bold"],
                text_color=COLORS["text_main"],
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                top,
                text=f"{item['count']} caso(s)  •  {item['percentage']}%",
                font=FONTS["tiny_bold"],
                text_color=color,
            ).pack(side="right")

            bar = ctk.CTkProgressBar(
                cell,
                height=10,
                corner_radius=5,
                fg_color=COLORS["bg_body"],
                progress_color=color,
            )
            bar.set(min(1.0, max(0.03, item["percentage"] / 100.0)))
            bar.pack(fill="x")

    # ------------------------------------------------------------------
    # PANEL INFERIOR EN 2 COLUMNAS: CITAS PRÓXIMAS + PACIENTES RECIENTES
    # ------------------------------------------------------------------
    def _build_overview_columns(self):
        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=32, pady=(0, 28))
        grid.grid_columnconfigure(0, weight=1, uniform="ov")
        grid.grid_columnconfigure(1, weight=1, uniform="ov")

        # Columna 1: Recordatorios y próximas citas
        c_left = ctk.CTkFrame(
            grid,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        c_left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        lh = ctk.CTkFrame(c_left, fg_color="transparent")
        lh.pack(fill="x", padx=18, pady=(16, 10))
        ctk.CTkLabel(
            lh,
            text="Próximas Citas y Recordatorios",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            lh,
            text="Ver agenda →",
            width=105,
            height=28,
            corner_radius=RADIUS["sm"],
            fg_color="transparent",
            hover_color="#eff6ff",
            text_color=COLORS["primary"],
            font=FONTS["small_bold"],
            command=lambda: self.on_navigate("appointments"),
        ).pack(side="right")

        reminders = AppointmentService.get_reminders()
        if not reminders:
            ctk.CTkLabel(
                c_left,
                text="No hay citas próximas en los siguientes 30 días.",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
            ).pack(padx=18, pady=20)
        else:
            for item in reminders[:5]:
                app = item["appointment"]
                bg, fg = URGENCY_STYLES[item["urgency"]]

                row = ctk.CTkFrame(
                    c_left,
                    fg_color=COLORS["bg_body"],
                    corner_radius=RADIUS["md"],
                    border_width=1,
                    border_color=COLORS["border"],
                )
                row.pack(fill="x", padx=16, pady=4)

                r_in = ctk.CTkFrame(row, fg_color="transparent")
                r_in.pack(fill="x", padx=12, pady=8)

                top_r = ctk.CTkFrame(r_in, fg_color="transparent")
                top_r.pack(fill="x")
                ctk.CTkLabel(
                    top_r,
                    text=app["patientName"],
                    font=FONTS["small_bold"],
                    text_color=COLORS["primary_dark"],
                    anchor="w",
                ).pack(side="left", fill="x", expand=True)

                b = ctk.CTkFrame(top_r, fg_color=bg, corner_radius=5)
                b.pack(side="right")
                ctk.CTkLabel(b, text=item["tier"], font=FONTS["tiny_bold"], text_color=fg).pack(padx=7, pady=1)

                ctk.CTkLabel(
                    r_in,
                    text=f"{app['date']}  •  {app['timeBlock']}  •  {app.get('description', '')}",
                    font=FONTS["tiny_bold"],
                    text_color=COLORS["text_secondary"],
                    anchor="w",
                ).pack(fill="x", pady=(3, 0))

        ctk.CTkFrame(c_left, height=12, fg_color="transparent").pack()

        # Columna 2: Pacientes recientes
        c_right = ctk.CTkFrame(
            grid,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        c_right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        rh = ctk.CTkFrame(c_right, fg_color="transparent")
        rh.pack(fill="x", padx=18, pady=(16, 10))
        ctk.CTkLabel(
            rh,
            text="Expedientes Recientes",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            rh,
            text="Ver historias →",
            width=115,
            height=28,
            corner_radius=RADIUS["sm"],
            fg_color="transparent",
            hover_color="#eff6ff",
            text_color=COLORS["primary"],
            font=FONTS["small_bold"],
            command=lambda: self.on_navigate("clinical_history"),
        ).pack(side="right")

        patients = PatientService.list_patients()
        for p in patients[:5]:
            latest_idx = p["consultations"][-1].get("idx", "SIN IDX") if p["consultations"] else "SIN IDX"
            bg, fg = STATUS_STYLES.get(p["status"], ("#f1f5f9", COLORS["text_secondary"]))

            row = ctk.CTkFrame(
                c_right,
                fg_color=COLORS["bg_body"],
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color=COLORS["border"],
            )
            row.pack(fill="x", padx=16, pady=4)

            r_in = ctk.CTkFrame(row, fg_color="transparent")
            r_in.pack(fill="x", padx=12, pady=8)

            top_r = ctk.CTkFrame(r_in, fg_color="transparent")
            top_r.pack(fill="x")
            ctk.CTkLabel(
                top_r,
                text=f"{p['name']}  (C.I: {p['idCard']})",
                font=FONTS["small_bold"],
                text_color=COLORS["primary_dark"],
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

            b = ctk.CTkFrame(top_r, fg_color=bg, corner_radius=5)
            b.pack(side="right")
            ctk.CTkLabel(b, text=f"● {p['status']}", font=FONTS["tiny_bold"], text_color=fg).pack(padx=7, pady=1)

            ctk.CTkLabel(
                r_in,
                text=f"{len(p['consultations'])} consulta(s)  •  IDX: {latest_idx}",
                font=FONTS["tiny_bold"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).pack(fill="x", pady=(3, 0))

        ctk.CTkFrame(c_right, height=12, fg_color="transparent").pack()
