# views/appointments_view.py
import calendar
from datetime import date
from typing import Optional
import customtkinter as ctk

from components import DatePickerField, InputField, PrimaryButton, SelectField
from components.date_picker import DAY_HEADERS, MONTH_NAMES, parse_date
from config.theme import COLORS, FONTS, RADIUS
from services.appointment_service import AppointmentService
from services.patient_service import PatientService


URGENCY_STYLES = {
    "high": ("#fee2e2", "#b91c1c", "#fca5a5"),
    "medium": ("#fef3c7", "#92400e", "#fcd34d"),
    "low": ("#dbeafe", COLORS["primary_dark"], "#93c5fd"),
}


class AppointmentsView(ctk.CTkFrame):
    """
    Módulo de Control de Citas:
    - Barra superior de recordatorios activos (Hoy, 1 día, 15 días y 1 mes antes).
    - Calendario mensual interactivo con indicador de días ocupados.
    - Horario dinámico por bloques de tiempo (agendar, reagendar, completar, cancelar
      y personalizar bloques horarios de trabajo).
    - Asociación de cita con paciente registrado o paciente nuevo (no registrado).
    """

    def __init__(self, master):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        today = date.today()
        self.selected_date: date = today
        self.view_year: int = today.year
        self.view_month: int = today.month
        self.right_mode: str = "schedule"  # "schedule" | "create" | "reschedule" | "blocks"
        self.prefill_block: Optional[str] = None
        self.reschedule_target: Optional[dict] = None
        self.patient_link_mode: str = "Registrado"

        self._build_header()
        self._build_reminders_strip()
        self._build_body()

        self._refresh_all()

    # ------------------------------------------------------------------
    # ENCABEZADO DEL MÓDULO
    # ------------------------------------------------------------------
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(22, 10))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_col,
            text="Control de Citas",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            title_col,
            text="Calendario interactivo, bloques de tiempo dinámicos y recordatorios de próximas citas.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        PrimaryButton(
            header,
            text="+ Nueva cita",
            width=140,
            height=38,
            command=lambda: self._open_create_form(prefill_block=None),
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            header,
            text="Bloques de horario",
            width=160,
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["button"],
            command=self._open_blocks_manager,
        ).pack(side="right")

    # ------------------------------------------------------------------
    # FRANJA DE RECORDATORIOS (HOY / 1 DÍA / 15 DÍAS / 1 MES)
    # ------------------------------------------------------------------
    def _build_reminders_strip(self):
        self.reminders_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.reminders_card.pack(fill="x", padx=32, pady=(0, 14))

        hdr = ctk.CTkFrame(self.reminders_card, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(10, 6))

        ctk.CTkLabel(
            hdr,
            text="Recordatorios Activos (1 día, 15 días y 1 mes antes)",
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left")

        self.rem_count_lbl = ctk.CTkLabel(
            hdr,
            text="",
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
        )
        self.rem_count_lbl.pack(side="right")

        self.reminders_row = ctk.CTkFrame(self.reminders_card, fg_color="transparent")
        self.reminders_row.pack(fill="x", padx=14, pady=(0, 10))

    def _refresh_reminders(self):
        for child in self.reminders_row.winfo_children():
            child.destroy()

        reminders = AppointmentService.get_reminders()
        self.rem_count_lbl.configure(text=f"{len(reminders)} aviso(s) próximo(s)")

        if not reminders:
            ctk.CTkLabel(
                self.reminders_row,
                text="No hay recordatorios de citas pendientes en los próximos 30 días.",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).pack(fill="x", padx=4, pady=4)
            return

        # Mostrar hasta 4 recordatorios más próximos en tarjetas horizontales clicables
        shown = reminders[:4]
        for col in range(len(shown)):
            self.reminders_row.grid_columnconfigure(col, weight=1, uniform="rem_c")

        for idx, item in enumerate(shown):
            app = item["appointment"]
            bg, fg, border = URGENCY_STYLES[item["urgency"]]

            pill = ctk.CTkFrame(
                self.reminders_row,
                fg_color=bg,
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color=border,
                cursor="hand2",
            )
            pill.grid(row=0, column=idx, sticky="nsew", padx=4, pady=2)

            lbl_tier = ctk.CTkLabel(
                pill,
                text=item["tier"],
                font=FONTS["tiny_bold"],
                text_color=fg,
                anchor="w",
                cursor="hand2",
            )
            lbl_tier.pack(fill="x", padx=10, pady=(6, 0))

            lbl_pat = ctk.CTkLabel(
                pill,
                text=app["patientName"],
                font=FONTS["small_bold"],
                text_color=COLORS["text_main"],
                anchor="w",
                cursor="hand2",
            )
            lbl_pat.pack(fill="x", padx=10, pady=(1, 0))

            lbl_dt = ctk.CTkLabel(
                pill,
                text=f"{app['date']}  •  {app['timeBlock']}",
                font=FONTS["tiny_bold"],
                text_color=COLORS["text_secondary"],
                anchor="w",
                cursor="hand2",
            )
            lbl_dt.pack(fill="x", padx=10, pady=(0, 6))

            for w in (pill, lbl_tier, lbl_pat, lbl_dt):
                w.bind("<Button-1>", lambda _e, ds=app["date"]: self._jump_to_date(ds))

    # ------------------------------------------------------------------
    # CUERPO DIVIDIDO: CALENDARIO (IZQUIERDA) + AGENDA/FORMULARIO (DERECHA)
    # ------------------------------------------------------------------
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=32, pady=(0, 24))
        body.grid_columnconfigure(0, weight=38, uniform="app_split")
        body.grid_columnconfigure(1, weight=62, uniform="app_split")
        body.grid_rowconfigure(0, weight=1)

        # Panel izquierdo: calendario mensual
        self.cal_card = ctk.CTkFrame(
            body,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.cal_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self._build_calendar_shell()

        # Panel derecho: horario dinámico / formularios
        self.right_card = ctk.CTkFrame(
            body,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.right_card.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

    def _build_calendar_shell(self):
        nav = ctk.CTkFrame(self.cal_card, fg_color="transparent")
        nav.pack(fill="x", padx=16, pady=(16, 10))

        ctk.CTkButton(
            nav,
            text="<",
            width=32,
            height=32,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["bg_body"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            font=FONTS["label"],
            command=self._prev_month,
        ).pack(side="left")

        self.cal_month_label = ctk.CTkLabel(
            nav,
            text="",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
        )
        self.cal_month_label.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            nav,
            text=">",
            width=32,
            height=32,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["bg_body"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            font=FONTS["label"],
            command=self._next_month,
        ).pack(side="right")

        hdr = ctk.CTkFrame(self.cal_card, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(4, 4))
        for col, d_name in enumerate(DAY_HEADERS):
            hdr.grid_columnconfigure(col, weight=1, uniform="cal_hdr")
            ctk.CTkLabel(
                hdr,
                text=d_name,
                font=FONTS["tiny_bold"],
                text_color=COLORS["text_secondary"],
            ).grid(row=0, column=col, sticky="ew")

        self.cal_grid = ctk.CTkFrame(self.cal_card, fg_color="transparent")
        self.cal_grid.pack(fill="both", expand=True, padx=14, pady=(2, 10))
        for col in range(7):
            self.cal_grid.grid_columnconfigure(col, weight=1, uniform="cal_day")

        footer = ctk.CTkFrame(self.cal_card, fg_color="transparent")
        footer.pack(fill="x", padx=16, pady=(0, 14))

        ctk.CTkLabel(
            footer,
            text="• Día con citas agendadas",
            font=FONTS["tiny_bold"],
            text_color=COLORS["primary"],
        ).pack(side="left")

        ctk.CTkButton(
            footer,
            text="Ir a hoy",
            width=82,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["bg_body"],
            hover_color="#dbeafe",
            text_color=COLORS["primary_dark"],
            font=FONTS["tiny_bold"],
            command=self._go_today,
        ).pack(side="right")

    def _refresh_calendar(self):
        self.cal_month_label.configure(text=f"{MONTH_NAMES[self.view_month - 1]} {self.view_year}")
        for child in self.cal_grid.winfo_children():
            child.destroy()

        busy_days = AppointmentService.get_dates_with_appointments(self.view_year, self.view_month)
        weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(self.view_year, self.view_month)

        for r, week in enumerate(weeks):
            self.cal_grid.grid_rowconfigure(r, weight=1)
            for c, day in enumerate(week):
                if day == 0:
                    continue
                d = date(self.view_year, self.view_month, day)
                is_selected = d == self.selected_date
                has_apps = day in busy_days

                label_txt = f"{day} •" if has_apps else str(day)
                fg_bg = (
                    COLORS["primary"]
                    if is_selected
                    else ("#dbeafe" if has_apps else "transparent")
                )
                txt_color = (
                    COLORS["white"]
                    if is_selected
                    else (COLORS["primary_dark"] if has_apps else COLORS["text_main"])
                )

                ctk.CTkButton(
                    self.cal_grid,
                    text=label_txt,
                    height=38,
                    corner_radius=RADIUS["md"],
                    fg_color=fg_bg,
                    hover_color=COLORS["primary_dark"] if is_selected else "#bfdbfe",
                    text_color=txt_color,
                    font=FONTS["small_bold"] if (is_selected or has_apps) else FONTS["small"],
                    command=lambda picked=d: self._select_day(picked),
                ).grid(row=r, column=c, padx=2, pady=2, sticky="nsew")

    # ------------------------------------------------------------------
    # PANEL DERECHO: AGENDA DEL DÍA POR BLOQUES DE TIEMPO
    # ------------------------------------------------------------------
    def _clear_right(self):
        for child in self.right_card.winfo_children():
            child.destroy()

    def _refresh_all(self, feedback_msg: str = "", is_error: bool = False):
        self._refresh_reminders()
        self._refresh_calendar()
        if self.right_mode == "schedule":
            self._render_day_schedule(feedback_msg=feedback_msg, is_error=is_error)
        elif self.right_mode == "blocks":
            self._render_blocks_manager(feedback_msg=feedback_msg, is_error=is_error)

    def _render_day_schedule(self, feedback_msg: str = "", is_error: bool = False):
        self.right_mode = "schedule"
        self._clear_right()

        date_str = self.selected_date.strftime("%d/%m/%Y")
        day_apps = AppointmentService.list_by_date(date_str)
        apps_by_block = {a["timeBlock"]: a for a in day_apps}
        blocks = AppointmentService.get_time_blocks()

        # Incluir bloques extraordinarios si hay una cita agendada fuera de los bloques actuales
        for b in apps_by_block:
            if b not in blocks:
                blocks.append(b)
        blocks.sort()

        top = ctk.CTkFrame(self.right_card, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(18, 10))

        ctk.CTkLabel(
            top,
            text=f"Agenda del {date_str}",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            top,
            text=f"{len(day_apps)} cita(s)  •  {max(0, len(blocks) - len(day_apps))} bloque(s) libre(s)",
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
        ).pack(side="right")

        if feedback_msg:
            ctk.CTkLabel(
                self.right_card,
                text=feedback_msg,
                font=FONTS["small_bold"],
                text_color=COLORS["error"] if is_error else COLORS["success"],
                anchor="w",
            ).pack(fill="x", padx=20, pady=(0, 8))

        scroll = ctk.CTkScrollableFrame(self.right_card, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        for block in blocks:
            app = apps_by_block.get(block)
            if app is None:
                self._build_free_block_row(scroll, block)
            else:
                self._build_booked_block_row(scroll, block, app)

    def _build_free_block_row(self, parent, block: str):
        row = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_body"],
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color=COLORS["border"],
        )
        row.pack(fill="x", padx=4, pady=4)

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        ctk.CTkLabel(
            inner,
            text=block,
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            width=120,
            anchor="w",
        ).pack(side="left")

        badge = ctk.CTkFrame(inner, fg_color="#dcfce7", corner_radius=6)
        badge.pack(side="left", padx=(6, 0))
        ctk.CTkLabel(
            badge,
            text="DISPONIBLE",
            font=FONTS["tiny_bold"],
            text_color=COLORS["success"],
        ).pack(padx=8, pady=2)

        ctk.CTkButton(
            inner,
            text="+ Agendar",
            width=100,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_dark"],
            text_color=COLORS["white"],
            font=FONTS["tiny_bold"],
            command=lambda b=block: self._open_create_form(prefill_block=b),
        ).pack(side="right")

    def _build_booked_block_row(self, parent, block: str, app: dict):
        is_completed = app["status"] == "COMPLETADA"
        row = ctk.CTkFrame(
            parent,
            fg_color="#f0fdf4" if is_completed else "#eff6ff",
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color="#86efac" if is_completed else "#93c5fd",
        )
        row.pack(fill="x", padx=4, pady=4)

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x")

        ctk.CTkLabel(
            top,
            text=f"{block}   |   {app['patientName']}",
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        reg_txt = "REGISTRADO" if app.get("isRegistered") else "NO REGISTRADO"
        reg_bg = "#dbeafe" if app.get("isRegistered") else "#fef3c7"
        reg_fg = COLORS["primary_dark"] if app.get("isRegistered") else "#92400e"
        reg_badge = ctk.CTkFrame(top, fg_color=reg_bg, corner_radius=6)
        reg_badge.pack(side="right", padx=(6, 0))
        ctk.CTkLabel(reg_badge, text=reg_txt, font=FONTS["tiny_bold"], text_color=reg_fg).pack(padx=7, pady=2)

        ctk.CTkLabel(
            inner,
            text=f"Descripción: {app.get('description') or '—'}   •   Estado: {app['status']}",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            wraplength=520,
            justify="left",
        ).pack(fill="x", pady=(4, 8))

        btns = ctk.CTkFrame(inner, fg_color="transparent")
        btns.pack(fill="x")

        if not is_completed:
            ctk.CTkButton(
                btns,
                text="Completar",
                width=92,
                height=28,
                corner_radius=RADIUS["sm"],
                fg_color="#dcfce7",
                hover_color="#bbf7d0",
                text_color=COLORS["success"],
                font=FONTS["tiny_bold"],
                command=lambda aid=app["id"]: self._complete_appointment(aid),
            ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btns,
            text="Reagendar",
            width=92,
            height=28,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["white"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["tiny_bold"],
            command=lambda a=app: self._open_reschedule_form(a),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btns,
            text="Eliminar",
            width=82,
            height=28,
            corner_radius=RADIUS["sm"],
            fg_color="#fee2e2",
            hover_color="#fecaca",
            text_color=COLORS["error"],
            font=FONTS["tiny_bold"],
            command=lambda aid=app["id"]: self._delete_appointment(aid),
        ).pack(side="right")

    # ------------------------------------------------------------------
    # FORMULARIO: AGENDAR NUEVA CITA / REAGENDAR CITA
    # ------------------------------------------------------------------
    def _open_create_form(self, prefill_block: Optional[str] = None):
        self.right_mode = "create"
        self.prefill_block = prefill_block
        self.reschedule_target = None
        self.patient_link_mode = "Registrado"
        self._render_appointment_form()

    def _open_reschedule_form(self, app: dict):
        self.right_mode = "reschedule"
        self.reschedule_target = app
        self._render_appointment_form()

    def _render_appointment_form(self, feedback_msg: str = ""):
        self._clear_right()
        is_reschedule = self.right_mode == "reschedule" and self.reschedule_target is not None
        scroll = ctk.CTkScrollableFrame(self.right_card, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=20, pady=18)

        title = (
            f"Reagendar Cita — {self.reschedule_target['patientName']}"
            if is_reschedule
            else "Agendar Nueva Cita"
        )
        ctk.CTkLabel(
            scroll,
            text=title,
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        row1 = ctk.CTkFrame(scroll, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 12))
        row1.grid_columnconfigure(0, weight=1, uniform="af1")
        row1.grid_columnconfigure(1, weight=1, uniform="af1")

        self.f_date = DatePickerField(row1, label="Fecha de la cita *", allow_future=True)
        default_date = (
            self.reschedule_target["date"]
            if is_reschedule
            else self.selected_date.strftime("%d/%m/%Y")
        )
        self.f_date.set(default_date)
        self.f_date.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        blocks = AppointmentService.get_time_blocks()
        self.f_block = SelectField(
            row1,
            values=blocks,
            label="Bloque horario *",
            height=42,
        )
        default_block = (
            self.reschedule_target["timeBlock"]
            if is_reschedule and self.reschedule_target["timeBlock"] in blocks
            else (self.prefill_block if self.prefill_block in blocks else blocks[0])
        )
        self.f_block.set(default_block)
        self.f_block.grid(row=0, column=1, sticky="ew", padx=(10, 0))

        # Selector de paciente (solo al crear cita nueva)
        if not is_reschedule:
            ctk.CTkLabel(
                scroll,
                text="Paciente de la cita *",
                font=FONTS["label"],
                text_color=COLORS["text_main"],
                anchor="w",
            ).pack(fill="x", pady=(4, 6))

            self.pat_mode_switch = ctk.CTkSegmentedButton(
                scroll,
                values=["Registrado", "No registrado (nuevo)"],
                command=self._on_pat_mode_switch,
                height=34,
                corner_radius=RADIUS["md"],
                fg_color=COLORS["border"],
                selected_color=COLORS["primary"],
                selected_hover_color=COLORS["primary_dark"],
                unselected_color=COLORS["border"],
                text_color=COLORS["text_main"],
                font=FONTS["small_bold"],
            )
            self.pat_mode_switch.set(self.patient_link_mode)
            self.pat_mode_switch.pack(fill="x", pady=(0, 10))

            self.pat_input_container = ctk.CTkFrame(scroll, fg_color="transparent")
            self.pat_input_container.pack(fill="x", pady=(0, 12))
            self._render_patient_link_input()

        # Descripción de la cita
        ctk.CTkLabel(
            scroll,
            text="Descripción / Motivo de la cita",
            font=FONTS["label"],
            text_color=COLORS["text_main"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.f_desc = ctk.CTkTextbox(
            scroll,
            height=80,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_main"],
            font=FONTS["input"],
        )
        self.f_desc.pack(fill="x", pady=(0, 10))
        if is_reschedule:
            self.f_desc.insert("1.0", self.reschedule_target.get("description", ""))

        self.form_feedback = ctk.CTkLabel(
            scroll,
            text=feedback_msg,
            font=FONTS["small_bold"],
            text_color=COLORS["error"],
            anchor="w",
        )
        self.form_feedback.pack(fill="x", pady=(2, 10))

        actions = ctk.CTkFrame(scroll, fg_color="transparent")
        actions.pack(fill="x")

        ctk.CTkButton(
            actions,
            text="Cancelar",
            width=115,
            height=40,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            hover_color=COLORS["border"],
            text_color=COLORS["text_main"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["button"],
            command=self._back_to_schedule,
        ).pack(side="right", padx=(10, 0))

        PrimaryButton(
            actions,
            text="Confirmar reagendado" if is_reschedule else "Agendar cita",
            width=185,
            height=40,
            command=self._handle_submit_appointment,
        ).pack(side="right")

    def _on_pat_mode_switch(self, value: str):
        self.patient_link_mode = value
        self._render_patient_link_input()

    def _render_patient_link_input(self):
        for child in self.pat_input_container.winfo_children():
            child.destroy()

        if self.patient_link_mode == "Registrado":
            patients = PatientService.list_patients()
            self._patient_options: dict[str, dict] = {}
            labels = []
            for p in patients:
                lbl = f"ID #{p['id']} — {p['name']} (C.I: {p['idCard']})"
                self._patient_options[lbl] = p
                labels.append(lbl)

            if not labels:
                labels = ["Sin pacientes registrados"]

            self.f_pat_menu = SelectField(
                self.pat_input_container,
                values=labels,
                height=42,
            )
            self.f_pat_menu.set(labels[0])
            self.f_pat_menu.pack(fill="x")
        else:
            self.f_pat_name = InputField(
                self.pat_input_container,
                label="Nombre completo del paciente nuevo",
                placeholder="EJ: LUIS ALBERTO PERDOMO",
            )
            self.f_pat_name.pack(fill="x")

    def _handle_submit_appointment(self):
        date_str = self.f_date.get()
        time_block = self.f_block.get()
        desc = self.f_desc.get("1.0", "end").strip()

        if self.right_mode == "reschedule" and self.reschedule_target is not None:
            ok, msg, updated = AppointmentService.reschedule_appointment(
                app_id=self.reschedule_target["id"],
                new_date=date_str,
                new_block=time_block,
                description=desc,
            )
            if not ok:
                self.form_feedback.configure(text=msg)
                return
            self._jump_to_date(updated["date"], feedback_msg=msg)
            return

        if self.patient_link_mode == "Registrado":
            chosen = self._patient_options.get(self.f_pat_menu.get())
            if not chosen:
                self.form_feedback.configure(text="Selecciona un paciente registrado válido.")
                return
            patient_id = chosen["id"]
            patient_name = chosen["name"]
        else:
            patient_id = None
            patient_name = self.f_pat_name.get()

        ok, msg, created = AppointmentService.create_appointment(
            {
                "date": date_str,
                "timeBlock": time_block,
                "patientId": patient_id,
                "patientName": patient_name,
                "description": desc,
            }
        )
        if not ok:
            self.form_feedback.configure(text=msg)
            return

        self._jump_to_date(created["date"], feedback_msg=msg)

    # ------------------------------------------------------------------
    # PANEL DINÁMICO: CONFIGURACIÓN DE BLOQUES DE TIEMPO
    # ------------------------------------------------------------------
    def _open_blocks_manager(self):
        self.right_mode = "blocks"
        self._render_blocks_manager()

    def _render_blocks_manager(self, feedback_msg: str = "", is_error: bool = False):
        self._clear_right()

        container = ctk.CTkFrame(self.right_card, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=18)

        top = ctk.CTkFrame(container, fg_color="transparent")
        top.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            top,
            text="Bloques de Tiempo de Trabajo",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            top,
            text="← Volver a agenda",
            width=140,
            height=34,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            font=FONTS["small_bold"],
            command=self._back_to_schedule,
        ).pack(side="right")

        add_row = ctk.CTkFrame(container, fg_color="transparent")
        add_row.pack(fill="x", pady=(0, 10))

        self.new_block_entry = ctk.CTkEntry(
            add_row,
            placeholder_text="Nuevo bloque (ej: 17:00 - 18:00)",
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_main"],
            font=FONTS["input"],
        )
        self.new_block_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        PrimaryButton(
            add_row,
            text="Agregar bloque",
            width=145,
            height=38,
            command=self._handle_add_block,
        ).pack(side="right")

        if feedback_msg:
            ctk.CTkLabel(
                container,
                text=feedback_msg,
                font=FONTS["small_bold"],
                text_color=COLORS["error"] if is_error else COLORS["success"],
                anchor="w",
            ).pack(fill="x", pady=(0, 8))

        scroll = ctk.CTkScrollableFrame(container, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True)

        for block in AppointmentService.get_time_blocks():
            row = ctk.CTkFrame(
                scroll,
                fg_color=COLORS["bg_body"],
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color=COLORS["border"],
            )
            row.pack(fill="x", pady=4)

            ctk.CTkLabel(
                row,
                text=block,
                font=FONTS["label"],
                text_color=COLORS["primary_dark"],
                anchor="w",
            ).pack(side="left", padx=14, pady=10)

            ctk.CTkButton(
                row,
                text="Quitar",
                width=78,
                height=28,
                corner_radius=RADIUS["sm"],
                fg_color="#fee2e2",
                hover_color="#fecaca",
                text_color=COLORS["error"],
                font=FONTS["tiny_bold"],
                command=lambda b=block: self._handle_remove_block(b),
            ).pack(side="right", padx=12, pady=8)

    def _handle_add_block(self):
        ok, msg = AppointmentService.add_time_block(self.new_block_entry.get())
        self._render_blocks_manager(feedback_msg=msg, is_error=not ok)

    def _handle_remove_block(self, block: str):
        ok, msg = AppointmentService.remove_time_block(block)
        self._render_blocks_manager(feedback_msg=msg, is_error=not ok)

    # ------------------------------------------------------------------
    # NAVEGACIÓN DEL CALENDARIO Y ACCIONES RÁPIDAS
    # ------------------------------------------------------------------
    def _select_day(self, picked: date):
        self.selected_date = picked
        self.right_mode = "schedule"
        self._refresh_all()

    def _jump_to_date(self, date_str: str, feedback_msg: str = ""):
        parsed = parse_date(date_str)
        if parsed:
            self.selected_date = parsed
            self.view_year = parsed.year
            self.view_month = parsed.month
        self.right_mode = "schedule"
        self._refresh_all(feedback_msg=feedback_msg)

    def _go_today(self):
        today = date.today()
        self.selected_date = today
        self.view_year = today.year
        self.view_month = today.month
        self.right_mode = "schedule"
        self._refresh_all()

    def _prev_month(self):
        if self.view_month == 1:
            self.view_month = 12
            self.view_year -= 1
        else:
            self.view_month -= 1
        self._refresh_calendar()

    def _next_month(self):
        if self.view_month == 12:
            self.view_month = 1
            self.view_year += 1
        else:
            self.view_month += 1
        self._refresh_calendar()

    def _back_to_schedule(self):
        self.right_mode = "schedule"
        self._refresh_all()

    def _complete_appointment(self, app_id: int):
        ok, msg = AppointmentService.update_status(app_id, "COMPLETADA")
        self._refresh_all(feedback_msg=msg, is_error=not ok)

    def _delete_appointment(self, app_id: int):
        ok, msg = AppointmentService.delete_appointment(app_id)
        self._refresh_all(feedback_msg=msg, is_error=not ok)
