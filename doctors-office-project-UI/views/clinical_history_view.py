# views/clinical_history_view.py
from tkinter import filedialog
from typing import Optional
import customtkinter as ctk

from components import DatePickerField, InputField, PrimaryButton, SelectField
from config.theme import COLORS, FONTS, RADIUS
from services.patient_service import PATIENT_STATUSES, REPORT_TYPES, PatientService
from services.pdf_export_service import PdfExportService
from services.user_service import UserService


STATUS_STYLES = {
    "ACTIVO": ("#dcfce7", COLORS["success"]),
    "RECUPERADO": ("#dbeafe", COLORS["primary_dark"]),
    "DESHABILITADO": ("#f1f5f9", COLORS["text_secondary"]),
}


class ClinicalHistoryView(ctk.CTkFrame):
    """
    Módulo de Control de Historias Clínicas:
    - Consulta de expedientes filtrables por nombre, ID, cédula y estado.
    - Visualización cronológica de Primera Valoración y Controles.
    - Generación y exportación de 3 tipos de reportes por paciente + reporte general de morbilidad.
    - Gestión de estado del paciente (ACTIVO, RECUPERADO, DESHABILITADO) y eliminación con confirmación.
    """

    def __init__(self, master, current_user: dict):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        self.current_user = current_user or {}
        self.can_manage = (
            UserService.can_manage_users(self.current_user)
            or "HISTORIAS_GESTION" in self.current_user.get("permissions", [])
        )

        self.selected_patient_id: Optional[int] = None
        self.mode: str = "empty"  # "empty" | "patient" | "general_report"
        self.confirming_delete: bool = False
        self.is_editing_patient: bool = False
        self.status_filter: str = "TODOS"

        self._build_header()
        self._build_body()
        self._refresh_list()

    # ------------------------------------------------------------------
    # ENCABEZADO DEL MÓDULO
    # ------------------------------------------------------------------
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(24, 14))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_col,
            text="Control de Historias Clínicas",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            title_col,
            text="Consulta expedientes almacenados, genera reportes médicos y gestiona el estado de los pacientes.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        PrimaryButton(
            header,
            text="Reporte general",
            width=165,
            height=40,
            command=self._show_general_report,
        ).pack(side="right", padx=(16, 0))

    # ------------------------------------------------------------------
    # CUERPO DIVIDIDO: DIRECTORIO (IZQUIERDA) + EXPEDIENTE (DERECHA)
    # ------------------------------------------------------------------
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=32, pady=(0, 26))
        body.grid_columnconfigure(0, weight=40, uniform="hist_split")
        body.grid_columnconfigure(1, weight=60, uniform="hist_split")
        body.grid_rowconfigure(0, weight=1)

        # Panel izquierdo: buscador + filtro + listado
        left_card = ctk.CTkFrame(
            body,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        controls = ctk.CTkFrame(left_card, fg_color="transparent")
        controls.pack(fill="x", padx=16, pady=(16, 8))

        self.search_entry = ctk.CTkEntry(
            controls,
            placeholder_text="Buscar por nombre, ID o cédula...",
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_main"],
            placeholder_text_color=COLORS["text_secondary"],
            font=FONTS["input"],
        )
        self.search_entry.pack(fill="x", pady=(0, 8))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._refresh_list())

        filter_row = ctk.CTkFrame(controls, fg_color="transparent")
        filter_row.pack(fill="x")

        ctk.CTkLabel(
            filter_row,
            text="Estado:",
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(2, 8))

        self.filter_menu = SelectField(
            filter_row,
            values=["TODOS"] + PATIENT_STATUSES,
            command=self._on_filter_change,
            height=34,
        )
        self.filter_menu.set("TODOS")
        self.filter_menu.pack(side="left", fill="x", expand=True)

        self.count_label = ctk.CTkLabel(
            left_card,
            text="",
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        )
        self.count_label.pack(fill="x", padx=18, pady=(2, 4))

        self.list_scroll = ctk.CTkScrollableFrame(left_card, fg_color="transparent", corner_radius=0)
        self.list_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 12))

        # Panel derecho: expediente o reporte general
        self.detail_card = ctk.CTkFrame(
            body,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.detail_card.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        self._render_empty()

    # ------------------------------------------------------------------
    # LISTADO Y FILTRADO DE PACIENTES
    # ------------------------------------------------------------------
    def _on_filter_change(self, value: str):
        self.status_filter = value
        self._refresh_list()
        if self.mode == "general_report":
            self._show_general_report()

    def _refresh_list(self):
        for child in self.list_scroll.winfo_children():
            child.destroy()

        patients = PatientService.list_patients(self.search_entry.get())
        if self.status_filter != "TODOS":
            patients = [p for p in patients if p["status"] == self.status_filter]

        self.count_label.configure(text=f"{len(patients)} expediente(s) encontrado(s)")

        if not patients:
            ctk.CTkLabel(
                self.list_scroll,
                text="No hay historias clínicas con ese filtro.",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
            ).pack(pady=32)
            return

        for p in patients:
            self._build_patient_row(p)

    def _build_patient_row(self, p: dict):
        pid = p["id"]
        is_selected = pid == self.selected_patient_id and self.mode == "patient"

        row = ctk.CTkFrame(
            self.list_scroll,
            fg_color="#eff6ff" if is_selected else COLORS["bg_body"],
            corner_radius=RADIUS["md"],
            border_width=2 if is_selected else 1,
            border_color=COLORS["primary"] if is_selected else COLORS["border"],
            cursor="hand2",
        )
        row.pack(fill="x", padx=4, pady=5)

        inner = ctk.CTkFrame(row, fg_color="transparent", cursor="hand2")
        inner.pack(fill="x", padx=14, pady=10)

        top = ctk.CTkFrame(inner, fg_color="transparent", cursor="hand2")
        top.pack(fill="x")

        name_lbl = ctk.CTkLabel(
            top,
            text=p["name"],
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            anchor="w",
            cursor="hand2",
        )
        name_lbl.pack(side="left", fill="x", expand=True)

        bg, fg = STATUS_STYLES.get(p["status"], ("#f1f5f9", COLORS["text_secondary"]))
        badge = ctk.CTkFrame(top, fg_color=bg, corner_radius=6, cursor="hand2")
        badge.pack(side="right", padx=(6, 0))

        badge_lbl = ctk.CTkLabel(
            badge,
            text=f"● {p['status']}",
            font=FONTS["tiny_bold"],
            text_color=fg,
            cursor="hand2",
        )
        badge_lbl.pack(padx=7, pady=2)

        meta = ctk.CTkLabel(
            inner,
            text=f"ID #{pid}  •  C.I: {p['idCard']}  •  {len(p['consultations'])} consulta(s)",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            cursor="hand2",
        )
        meta.pack(fill="x", pady=(4, 0))

        for w in (row, inner, top, name_lbl, badge, badge_lbl, meta):
            w.bind("<Button-1>", lambda _e, target_id=pid: self._select_patient(target_id))

    # ------------------------------------------------------------------
    # PANEL DERECHO: EXPEDIENTE DEL PACIENTE
    # ------------------------------------------------------------------
    def _clear_detail(self):
        for child in self.detail_card.winfo_children():
            child.destroy()

    def _render_empty(self, feedback_msg: str = ""):
        self.mode = "empty"
        self.confirming_delete = False
        self._clear_detail()

        box = ctk.CTkFrame(self.detail_card, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            box,
            text="Expediente Clínico",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
        ).pack(pady=(0, 6))

        ctk.CTkLabel(
            box,
            text="Selecciona un paciente del listado izquierdo para consultar\nsu historia clínica, gestionar su estado o generar reportes.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            justify="center",
        ).pack()

        if feedback_msg:
            ctk.CTkLabel(
                box,
                text=feedback_msg,
                font=FONTS["small_bold"],
                text_color=COLORS["success"],
            ).pack(pady=(14, 0))

    def _select_patient(self, patient_id: int):
        self.selected_patient_id = patient_id
        self.mode = "patient"
        self.confirming_delete = False
        self.is_editing_patient = False
        self._refresh_list()
        self._render_patient_detail()

    def _render_patient_detail(self, feedback_msg: str = "", is_error: bool = False):
        self._clear_detail()
        patient = PatientService.get_by_id(self.selected_patient_id)
        if patient is None:
            self._render_empty()
            return

        wrapper = ctk.CTkFrame(self.detail_card, fg_color="transparent")
        wrapper.pack(fill="both", expand=True, padx=20, pady=18)

        # Cabecera del expediente
        header = ctk.CTkFrame(wrapper, fg_color="transparent")
        header.pack(fill="x", pady=(0, 10))

        left_h = ctk.CTkFrame(header, fg_color="transparent")
        left_h.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            left_h,
            text=f"{patient['name']}  (ID #{patient['id']})",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            left_h,
            text=(
                f"C.I: {patient['idCard']}  •  {patient['age']} años  •  {patient.get('origin', '—')}\n"
                f"Ingreso: {patient.get('registeredAt', '—')}  •  Última modificación: {patient.get('updatedAt', '—')}"
            ),
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            justify="left",
        ).pack(fill="x", pady=(2, 0))

        bg, fg = STATUS_STYLES.get(patient["status"], ("#f1f5f9", COLORS["text_secondary"]))
        badge = ctk.CTkFrame(header, fg_color=bg, corner_radius=RADIUS["md"])
        badge.pack(side="right", padx=(10, 0))
        ctk.CTkLabel(
            badge,
            text=f"● {patient['status']}",
            font=FONTS["tiny_bold"],
            text_color=fg,
        ).pack(padx=12, pady=6)

        # Barra de gestión de estado y eliminación (si tiene permiso)
        if self.can_manage:
            mgmt = ctk.CTkFrame(
                wrapper,
                fg_color=COLORS["bg_body"],
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color=COLORS["border"],
            )
            mgmt.pack(fill="x", pady=(0, 10))

            m_inner = ctk.CTkFrame(mgmt, fg_color="transparent")
            m_inner.pack(fill="x", padx=12, pady=8)

            ctk.CTkLabel(
                m_inner,
                text="Estado del paciente:",
                font=FONTS["small_bold"],
                text_color=COLORS["text_main"],
            ).pack(side="left", padx=(0, 8))

            self.detail_status_menu = SelectField(
                m_inner,
                values=PATIENT_STATUSES,
                height=34,
                width=160,
            )
            self.detail_status_menu.set(patient["status"])
            self.detail_status_menu.pack(side="left", padx=(0, 8))

            PrimaryButton(
                m_inner,
                text="Aplicar estado",
                width=125,
                height=32,
                command=lambda: self._handle_update_status(patient["id"]),
            ).pack(side="left")

            ctk.CTkButton(
                m_inner,
                text="Eliminar expediente",
                width=140,
                height=32,
                corner_radius=RADIUS["sm"],
                fg_color="#fee2e2",
                hover_color="#fecaca",
                text_color=COLORS["error"],
                font=FONTS["small_bold"],
                command=self._ask_delete,
            ).pack(side="right")

        # Confirmación inline de eliminación
        if self.confirming_delete and self.can_manage:
            del_bar = ctk.CTkFrame(
                wrapper,
                fg_color="#fef2f2",
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color="#fca5a5",
            )
            del_bar.pack(fill="x", pady=(0, 10))

            ctk.CTkLabel(
                del_bar,
                text=f"¿Confirmas eliminar el expediente y datos personales de {patient['name']}?",
                font=FONTS["small_bold"],
                text_color=COLORS["error"],
                anchor="w",
            ).pack(side="left", fill="x", expand=True, padx=12, pady=10)

            ctk.CTkButton(
                del_bar,
                text="Cancelar",
                width=80,
                height=30,
                corner_radius=RADIUS["sm"],
                fg_color=COLORS["white"],
                hover_color=COLORS["border"],
                text_color=COLORS["text_main"],
                font=FONTS["tiny_bold"],
                command=self._cancel_delete,
            ).pack(side="right", padx=(6, 10), pady=8)

            ctk.CTkButton(
                del_bar,
                text="Sí, eliminar",
                width=96,
                height=30,
                corner_radius=RADIUS["sm"],
                fg_color=COLORS["error"],
                hover_color="#b91c1c",
                text_color=COLORS["white"],
                font=FONTS["tiny_bold"],
                command=lambda: self._handle_delete_patient(patient["id"]),
            ).pack(side="right", pady=8)

        if feedback_msg:
            ctk.CTkLabel(
                wrapper,
                text=feedback_msg,
                font=FONTS["small_bold"],
                text_color=COLORS["error"] if is_error else COLORS["success"],
                anchor="w",
            ).pack(fill="x", pady=(0, 8))

        # Pestañas del expediente
        tabs = ctk.CTkTabview(
            wrapper,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            segmented_button_fg_color=COLORS["border"],
            segmented_button_selected_color=COLORS["primary"],
            segmented_button_selected_hover_color=COLORS["primary_dark"],
            segmented_button_unselected_color=COLORS["border"],
            segmented_button_unselected_hover_color="#cbd5e1",
            text_color=COLORS["text_main"],
        )
        tabs.pack(fill="both", expand=True)

        tab_summary = tabs.add("Datos y Resumen")
        tab_history = tabs.add(f"Consultas ({len(patient['consultations'])})")
        tab_reports = tabs.add("Generar Reportes")

        self._build_summary_tab(tab_summary, patient)
        self._build_history_tab(tab_history, patient)
        self._build_reports_tab(tab_reports, patient)

    def _build_summary_tab(self, parent, patient: dict):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=6, pady=6)

        latest = patient["consultations"][-1] if patient["consultations"] else {}

        # Tarjeta de información personal (lectura o edición)
        personal_card = ctk.CTkFrame(
            scroll,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color=COLORS["border"],
        )
        personal_card.pack(fill="x", pady=(0, 12))

        p_head = ctk.CTkFrame(personal_card, fg_color="transparent")
        p_head.pack(fill="x", padx=14, pady=(12, 6))

        ctk.CTkLabel(
            p_head,
            text="Información Personal del Paciente",
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        if self.can_manage and not self.is_editing_patient:
            PrimaryButton(
                p_head,
                text="Modificar datos",
                width=135,
                height=32,
                command=self._start_edit_patient,
            ).pack(side="right")

        if self.is_editing_patient and self.can_manage:
            form_grid = ctk.CTkFrame(personal_card, fg_color="transparent")
            form_grid.pack(fill="x", padx=14, pady=(6, 12))
            form_grid.grid_columnconfigure(0, weight=1, uniform="ed_p")
            form_grid.grid_columnconfigure(1, weight=1, uniform="ed_p")

            self.ed_name = InputField(form_grid, label="Nombre completo *")
            self.ed_name.set(patient["name"])
            self.ed_name.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 10))

            self.ed_id_card = InputField(form_grid, label="Cédula (8 a 9 dígitos) *")
            self.ed_id_card.set(patient["idCard"])
            self.ed_id_card.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=(0, 10))

            self.ed_birth = DatePickerField(
                form_grid,
                label="Fecha de nacimiento",
                on_date_selected=self._on_edit_birth_selected,
            )
            self.ed_birth.set(patient.get("birthDate") or "")
            self.ed_birth.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(0, 10))

            self.ed_age = InputField(form_grid, label="Edad (años) *")
            self.ed_age.set(str(patient.get("age", "")))
            self.ed_age.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(0, 10))

            self.ed_phone = InputField(form_grid, label="Teléfono")
            self.ed_phone.set(patient.get("phone") or "")
            self.ed_phone.grid(row=2, column=0, sticky="ew", padx=(0, 8), pady=(0, 10))

            self.ed_origin = InputField(form_grid, label="Proveniencia / Residencia")
            self.ed_origin.set(patient.get("origin") or "")
            self.ed_origin.grid(row=2, column=1, sticky="ew", padx=(8, 0), pady=(0, 10))

            actions = ctk.CTkFrame(personal_card, fg_color="transparent")
            actions.pack(fill="x", padx=14, pady=(0, 14))

            ctk.CTkButton(
                actions,
                text="Cancelar",
                width=105,
                height=36,
                corner_radius=RADIUS["md"],
                fg_color=COLORS["bg_body"],
                hover_color=COLORS["border"],
                text_color=COLORS["text_main"],
                border_width=1,
                border_color=COLORS["border"],
                font=FONTS["small_bold"],
                command=self._cancel_edit_patient,
            ).pack(side="right", padx=(8, 0))

            PrimaryButton(
                actions,
                text="Guardar cambios",
                width=150,
                height=36,
                command=lambda: self._handle_save_patient(patient["id"]),
            ).pack(side="right")
        else:
            info_rows = [
                ("Nombre completo", patient["name"]),
                ("Cédula de identidad", patient["idCard"]),
                ("Fecha de nacimiento", patient.get("birthDate") or "NO REGISTRADA"),
                ("Edad", f"{patient['age']} AÑOS"),
                ("Teléfono", patient.get("phone") or "NO REGISTRADO"),
                ("Proveniencia", patient.get("origin") or "NO ESPECIFICADA"),
                ("Estado actual", patient["status"]),
                ("Última modificación", patient.get("updatedAt") or "—"),
            ]

            grid = ctk.CTkFrame(personal_card, fg_color="transparent")
            grid.pack(fill="x", padx=6, pady=(0, 8))
            grid.grid_columnconfigure(0, weight=1, uniform="sum_c")
            grid.grid_columnconfigure(1, weight=1, uniform="sum_c")

            for idx, (label, val) in enumerate(info_rows):
                r, c = divmod(idx, 2)
                cell = ctk.CTkFrame(grid, fg_color="transparent")
                cell.grid(row=r, column=c, sticky="ew", padx=10, pady=6)
                ctk.CTkLabel(cell, text=label, font=FONTS["tiny_bold"], text_color=COLORS["text_secondary"], anchor="w").pack(fill="x")
                ctk.CTkLabel(cell, text=val, font=FONTS["label"], text_color=COLORS["text_main"], anchor="w").pack(fill="x")

        # Último diagnóstico y planificación
        dx_card = ctk.CTkFrame(scroll, fg_color=COLORS["white"], corner_radius=RADIUS["md"], border_width=1, border_color=COLORS["border"])
        dx_card.pack(fill="x")
        dx_in = ctk.CTkFrame(dx_card, fg_color="transparent")
        dx_in.pack(fill="x", padx=14, pady=12)

        ctk.CTkLabel(dx_in, text="Última Impresión Diagnóstica (IDX)", font=FONTS["tiny_bold"], text_color=COLORS["text_secondary"], anchor="w").pack(fill="x")
        ctk.CTkLabel(dx_in, text=latest.get("idx") or "SIN DIAGNÓSTICO REGISTRADO", font=FONTS["label"], text_color=COLORS["primary_dark"], anchor="w", wraplength=480, justify="left").pack(fill="x", pady=(2, 10))

        ctk.CTkLabel(dx_in, text="Planificación / Tratamiento vigente", font=FONTS["tiny_bold"], text_color=COLORS["text_secondary"], anchor="w").pack(fill="x")
        ctk.CTkLabel(dx_in, text=latest.get("planning") or "SIN PLANIFICACIÓN REGISTRADA", font=FONTS["small"], text_color=COLORS["text_main"], anchor="w", wraplength=480, justify="left").pack(fill="x", pady=(2, 0))

    def _build_history_tab(self, parent, patient: dict):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=6, pady=6)

        consultations = list(reversed(patient.get("consultations", [])))
        if not consultations:
            ctk.CTkLabel(scroll, text="Este paciente aún no tiene consultas registradas.", font=FONTS["small"], text_color=COLORS["text_secondary"]).pack(pady=24)
            return

        for c in consultations:
            card = ctk.CTkFrame(scroll, fg_color=COLORS["white"], corner_radius=RADIUS["md"], border_width=1, border_color=COLORS["border"])
            card.pack(fill="x", pady=(0, 10))

            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=14, pady=12)

            top = ctk.CTkFrame(inner, fg_color="transparent")
            top.pack(fill="x", pady=(0, 6))
            ctk.CTkLabel(top, text=f"{c.get('type', 'CONSULTA')} #{c.get('id', '')}", font=FONTS["label"], text_color=COLORS["primary_dark"], anchor="w").pack(side="left")
            ctk.CTkLabel(top, text=c.get("date", "—"), font=FONTS["tiny_bold"], text_color=COLORS["text_secondary"]).pack(side="right")

            pe = c.get("physicalExam", {})
            vitals = f"FR: {pe.get('fr', '—')} RPM  |  FC: {pe.get('fc', '—')} LPM  |  SatO2: {pe.get('satO2', '—')}%  |  Peso: {pe.get('weight', '—')} KG"
            ctk.CTkLabel(inner, text=vitals, font=FONTS["tiny_bold"], text_color=COLORS["primary"], anchor="w").pack(fill="x", pady=(0, 6))

            details = []
            if c.get("reason"):
                details.append(f"Motivo: {c['reason']}")
            if c.get("observations"):
                details.append(f"Observaciones: {c['observations']}")
            if c.get("idx"):
                details.append(f"IDX: {c['idx']}")
            if c.get("planning"):
                details.append(f"Planificación: {c['planning']}")
            if c.get("rxThorax"):
                rx = c["rxThorax"]
                details.append(f"Rx Tórax ({rx.get('date') or '—'} | Normal: {rx.get('normal') or '—'}): {rx.get('findings') or '—'}")
            if c.get("spirometry"):
                sp = c["spirometry"]
                details.append(f"Espirometría ({sp.get('date') or '—'}): {sp.get('result') or '—'}")
            if c.get("labs"):
                labs_str = ", ".join(f"{k.upper()}: {v}" for k, v in c["labs"].items())
                details.append(f"Laboratorios: {labs_str}")

            ctk.CTkLabel(
                inner,
                text="\n".join(details) if details else "Sin detalles adicionales.",
                font=FONTS["small"],
                text_color=COLORS["text_main"],
                anchor="w",
                justify="left",
                wraplength=490,
            ).pack(fill="x")

    def _build_reports_tab(self, parent, patient: dict):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=8, pady=8)

        # Fila 1: Tipo de reporte + Selector de consulta específica
        selectors = ctk.CTkFrame(container, fg_color="transparent")
        selectors.pack(fill="x", pady=(0, 8))
        selectors.grid_columnconfigure(0, weight=1, uniform="rep_s")
        selectors.grid_columnconfigure(1, weight=1, uniform="rep_s")

        self.report_type_menu = SelectField(
            selectors,
            values=REPORT_TYPES,
            command=lambda _v: self._refresh_patient_report_preview(patient["id"]),
            height=36,
        )
        self.report_type_menu.set(REPORT_TYPES[0])
        self.report_type_menu.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        # Mapa de etiquetas amigables -> consultation_id (None = Todas / Última)
        self._consult_map: dict[str, Optional[int]] = {"Todas / Última consulta": None}
        for c in patient.get("consultations", []):
            lbl = f"#{c['id']} — {c.get('date', '—')} ({c.get('type', 'CONSULTA')})"
            self._consult_map[lbl] = c["id"]

        self.report_consult_menu = SelectField(
            selectors,
            values=list(self._consult_map.keys()),
            command=lambda _v: self._refresh_patient_report_preview(patient["id"]),
            height=36,
        )
        self.report_consult_menu.set("Todas / Última consulta")
        self.report_consult_menu.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        # Fila 2: Botones de exportación (PDF profesional + TXT)
        actions = ctk.CTkFrame(container, fg_color="transparent")
        actions.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            actions,
            text="Vista previa del reporte:",
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            actions,
            text="Exportar TXT",
            width=120,
            height=34,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["small_bold"],
            command=lambda: self._export_patient_txt(patient),
        ).pack(side="right", padx=(8, 0))

        PrimaryButton(
            actions,
            text="Exportar PDF",
            width=130,
            height=34,
            command=lambda: self._export_patient_pdf(patient),
        ).pack(side="right")

        self.patient_report_box = ctk.CTkTextbox(
            container,
            font=("monospace", 11),
            fg_color=COLORS["white"],
            text_color=COLORS["text_main"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=RADIUS["md"],
        )
        self.patient_report_box.pack(fill="both", expand=True)

        self.patient_report_fb = ctk.CTkLabel(
            container,
            text="",
            font=FONTS["small"],
            text_color=COLORS["success"],
            anchor="w",
        )
        self.patient_report_fb.pack(fill="x", pady=(6, 0))

        self._refresh_patient_report_preview(patient["id"])

    def _selected_consultation_id(self) -> Optional[int]:
        return self._consult_map.get(self.report_consult_menu.get(), None)

    def _refresh_patient_report_preview(self, patient_id: int):
        rep_type = self.report_type_menu.get()
        consult_id = self._selected_consultation_id()
        ok, _msg, content = PatientService.generate_patient_report(
            patient_id, rep_type, consultation_id=consult_id
        )
        self.patient_report_box.configure(state="normal")
        self.patient_report_box.delete("1.0", "end")
        self.patient_report_box.insert("1.0", content if ok else "Error generando reporte.")
        self.patient_report_box.configure(state="disabled")

    def _export_patient_txt(self, patient: dict):
        rep_type = self.report_type_menu.get()
        consult_id = self._selected_consultation_id()
        ok, _msg, content = PatientService.generate_patient_report(
            patient["id"], rep_type, consultation_id=consult_id
        )
        if not ok:
            return

        suffix = f"_consulta{consult_id}" if consult_id is not None else ""
        default_name = f"historia_{patient['idCard']}{suffix}.txt"
        path = filedialog.asksaveasfilename(
            title="Exportar reporte clínico (TXT)",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("Archivo de texto", "*.txt")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        self.patient_report_fb.configure(text=f"TXT exportado en: {path}", text_color=COLORS["success"])

    def _export_patient_pdf(self, patient: dict):
        rep_type = self.report_type_menu.get()
        consult_id = self._selected_consultation_id()
        suffix = f"_consulta{consult_id}" if consult_id is not None else ""
        default_name = f"informe_neumonologia_{patient['idCard']}{suffix}.pdf"

        path = filedialog.asksaveasfilename(
            title="Exportar informe médico (PDF)",
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("Documento PDF", "*.pdf")],
        )
        if not path:
            return

        ok, msg = PdfExportService.export_patient_pdf(
            patient_id=patient["id"],
            report_type=rep_type,
            output_path=path,
            consultation_id=consult_id,
        )
        self.patient_report_fb.configure(
            text=msg,
            text_color=COLORS["success"] if ok else COLORS["error"],
        )

    # ------------------------------------------------------------------
    # REPORTE GENERAL DE HISTORIAS Y MORBILIDAD
    # ------------------------------------------------------------------
    def _show_general_report(self):
        self.mode = "general_report"
        self.confirming_delete = False
        self._refresh_list()
        self._clear_detail()

        container = ctk.CTkFrame(self.detail_card, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        top = ctk.CTkFrame(container, fg_color="transparent")
        top.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            top,
            text=f"Reporte General de Historias ({self.status_filter})",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            top,
            text="Exportar TXT",
            width=120,
            height=36,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["small_bold"],
            command=self._export_general_report_txt,
        ).pack(side="right", padx=(8, 0))

        PrimaryButton(
            top,
            text="Exportar PDF",
            width=130,
            height=36,
            command=self._export_general_report_pdf,
        ).pack(side="right")

        content = PatientService.generate_general_morbidity_report(self.status_filter)
        box = ctk.CTkTextbox(
            container,
            font=("monospace", 11),
            fg_color=COLORS["bg_body"],
            text_color=COLORS["text_main"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=RADIUS["md"],
        )
        box.pack(fill="both", expand=True)
        box.insert("1.0", content)
        box.configure(state="disabled")

        self.gen_report_fb = ctk.CTkLabel(
            container,
            text="",
            font=FONTS["small"],
            text_color=COLORS["success"],
            anchor="w",
        )
        self.gen_report_fb.pack(fill="x", pady=(8, 0))

    def _export_general_report_txt(self):
        path = filedialog.asksaveasfilename(
            title="Exportar reporte general de historias clínicas (TXT)",
            defaultextension=".txt",
            initialfile=f"reporte_historias_{self.status_filter.lower()}.txt",
            filetypes=[("Archivo de texto", "*.txt")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(PatientService.generate_general_morbidity_report(self.status_filter))
        self.gen_report_fb.configure(text=f"TXT exportado en: {path}", text_color=COLORS["success"])

    def _export_general_report_pdf(self):
        path = filedialog.asksaveasfilename(
            title="Exportar reporte general de historias clínicas (PDF)",
            defaultextension=".pdf",
            initialfile=f"reporte_historias_{self.status_filter.lower()}.pdf",
            filetypes=[("Documento PDF", "*.pdf")],
        )
        if not path:
            return
        ok, msg = PdfExportService.export_general_morbidity_pdf(path, self.status_filter)
        self.gen_report_fb.configure(
            text=msg,
            text_color=COLORS["success"] if ok else COLORS["error"],
        )

    # ------------------------------------------------------------------
    # ACCIONES DE GESTIÓN (EDICIÓN, ESTADO Y ELIMINACIÓN)
    # ------------------------------------------------------------------
    def _start_edit_patient(self):
        self.is_editing_patient = True
        self.confirming_delete = False
        self._render_patient_detail()

    def _cancel_edit_patient(self):
        self.is_editing_patient = False
        self._render_patient_detail()

    def _on_edit_birth_selected(self, _date_str: str, age: Optional[int]):
        if age is not None:
            self.ed_age.set(str(age))

    def _handle_save_patient(self, patient_id: int):
        payload = {
            "name": self.ed_name.get(),
            "idCard": self.ed_id_card.get(),
            "birthDate": self.ed_birth.get(),
            "age": self.ed_age.get(),
            "phone": self.ed_phone.get(),
            "origin": self.ed_origin.get(),
        }
        ok, message, _updated = PatientService.update_patient(patient_id, payload)
        if not ok:
            self._render_patient_detail(feedback_msg=message, is_error=True)
            return

        self.is_editing_patient = False
        self._refresh_list()
        self._render_patient_detail(feedback_msg=message, is_error=False)

    def _handle_update_status(self, patient_id: int):
        new_status = self.detail_status_menu.get()
        ok, message = PatientService.update_status(patient_id, new_status)
        self._refresh_list()
        self._render_patient_detail(feedback_msg=message, is_error=not ok)

    def _ask_delete(self):
        self.confirming_delete = True
        self._render_patient_detail()

    def _cancel_delete(self):
        self.confirming_delete = False
        self._render_patient_detail()

    def _handle_delete_patient(self, patient_id: int):
        ok, message = PatientService.delete_patient(patient_id)
        if not ok:
            self.confirming_delete = False
            self._render_patient_detail(feedback_msg=message, is_error=True)
            return

        self.selected_patient_id = None
        self._refresh_list()
        self._render_empty(feedback_msg=message)
