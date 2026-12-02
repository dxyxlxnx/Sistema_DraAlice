# views/consultations_view.py
from typing import Optional
import customtkinter as ctk

from components import DatePickerField, InputField, PrimaryButton, SelectField
from config.theme import COLORS, FONTS, RADIUS
from services.patient_service import PATIENT_STATUSES, PatientService


STATUS_STYLES = {
    "ACTIVO": ("#dcfce7", COLORS["success"]),
    "RECUPERADO": ("#dbeafe", COLORS["primary_dark"]),
    "DESHABILITADO": ("#f1f5f9", COLORS["text_secondary"]),
}


class ConsultationsView(ctk.CTkFrame):
    """
    Módulo principal de Consultas Médicas y Control:
    - Primera Valoración: registro de paciente nuevo + antecedentes/interrogatorio +
      examen físico/funcional + observaciones + 3 apartados opcionales (Rx, Espirometría, Laboratorios).
    - Control: búsqueda/filtrado de paciente por nombre, ID o cédula +
      nueva epidemiología, nuevos antecedentes, examen físico/observaciones,
      estudios opcionales, planificación y cambio de estado (ACTIVO, RECUPERADO, DESHABILITADO).
    """

    def __init__(self, master):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        self.current_mode = "Primera Valoración"
        self.selected_patient_id: Optional[int] = None

        self._build_header()

        self.body_container = ctk.CTkFrame(self, fg_color="transparent")
        self.body_container.pack(fill="both", expand=True)

        self._render_first_assessment()

    # ------------------------------------------------------------------
    # ENCABEZADO Y SELECTOR DE FLUJO (PRIMERA VALORACIÓN | CONTROL)
    # ------------------------------------------------------------------
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(24, 14))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_col,
            text="Consultas Médicas y Control",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            title_col,
            text="Flujo clínico principal: registra pacientes de primera valoración o realiza controles evolutivos.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        self.mode_switch = ctk.CTkSegmentedButton(
            header,
            values=["Primera Valoración", "Control de Paciente"],
            command=self._on_mode_change,
            height=40,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["border"],
            unselected_color=COLORS["border"],
            unselected_hover_color="#cbd5e1",
            selected_color=COLORS["primary"],
            selected_hover_color=COLORS["primary_dark"],
            text_color=COLORS["text_main"],
            text_color_disabled=COLORS["white"],
            font=FONTS["label"],
        )
        self.mode_switch.set("Primera Valoración")
        self.mode_switch.pack(side="right", padx=(16, 0))

    def _on_mode_change(self, value: str):
        self.current_mode = value
        if value == "Primera Valoración":
            self._render_first_assessment()
        else:
            self._render_control_mode()

    def _clear_body(self):
        for child in self.body_container.winfo_children():
            child.destroy()

    # ==================================================================
    # SUBMÓDULO 1: PRIMERA VALORACIÓN (PACIENTE NUEVO)
    # ==================================================================
    def _render_first_assessment(self, feedback_msg: str = "", is_error: bool = False):
        self._clear_body()
        scroll = ctk.CTkScrollableFrame(self.body_container, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        # --- 1. Datos Personales ---
        sec1 = self._create_section_card(
            scroll,
            "1. Información Personal del Paciente",
            "Registro inicial del expediente. La cédula debe ser un número entero de 8 a 9 dígitos.",
        )
        g1 = self._create_grid(sec1, cols=3)
        self.fa_name = InputField(g1, label="Nombre completo *", placeholder="EJ: MARÍA GÓMEZ")
        self.fa_name.grid(row=0, column=0, columnspan=2, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.fa_id_card = InputField(g1, label="Cédula (8 a 9 dígitos) *", placeholder="EJ: 18450120")
        self.fa_id_card.grid(row=0, column=2, sticky="ew", padx=(10, 0), pady=(0, 12))

        self.fa_birth = DatePickerField(
            g1,
            label="Fecha de nacimiento",
            placeholder="DD/MM/AAAA",
            on_date_selected=self._on_fa_birth_selected,
        )
        self.fa_birth.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(0, 6))

        self.fa_age = InputField(g1, label="Edad (años) *", placeholder="Se calcula automático")
        self.fa_age.grid(row=1, column=1, sticky="ew", padx=5, pady=(0, 6))

        self.fa_phone = InputField(g1, label="Teléfono celular", placeholder="0414-0000000")
        self.fa_phone.grid(row=1, column=2, sticky="ew", padx=(10, 0), pady=(0, 6))

        self.fa_origin = InputField(g1, label="Proveniencia / Residencia", placeholder="EJ: SAN CRISTÓBAL, TÁCHIRA")
        self.fa_origin.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(6, 0))

        # --- 2. Interrogatorio Inicial, Antecedentes y Epidemiología ---
        sec2 = self._create_section_card(
            scroll,
            "2. Interrogatorio Inicial, Antecedentes y Epidemiología",
            "Motivo de valoración, enfermedad actual, antecedentes médicos y exposiciones respiratorias.",
        )
        g2 = self._create_grid(sec2, cols=2)
        self.fa_reason = InputField(g2, label="Motivo de valoración *", placeholder="EJ: TOS PERSISTENTE / DISNEA")
        self.fa_reason.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        self.fa_illness = self._create_textarea(g2, "Enfermedad actual", height=68)
        self.fa_illness.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        self.fa_personal_hist = self._create_textarea(g2, "Antecedentes personales", height=62)
        self.fa_personal_hist.grid(row=2, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.fa_surgical_hist = self._create_textarea(g2, "Antecedentes quirúrgicos y anestésicos", height=62)
        self.fa_surgical_hist.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        g2_epi = self._create_grid(sec2, cols=4)
        self.fa_occupation = InputField(g2_epi, label="Ocupación", placeholder="EJ: DOCENTE")
        self.fa_occupation.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(4, 10))

        self.fa_biomass = InputField(g2_epi, label="Exp. laboral / Biomasa", placeholder="SI / NO / TIPO")
        self.fa_biomass.grid(row=0, column=1, sticky="ew", padx=4, pady=(4, 10))

        self.fa_wood = InputField(g2_epi, label="Humo de leña (Hs/a)", placeholder="EJ: 0 HS/A")
        self.fa_wood.grid(row=0, column=2, sticky="ew", padx=4, pady=(4, 10))

        self.fa_birds = InputField(g2_epi, label="Exposición a aves", placeholder="SI / NO")
        self.fa_birds.grid(row=0, column=3, sticky="ew", padx=(8, 0), pady=(4, 10))

        self.fa_smoking = InputField(g2_epi, label="Tabaquismo", placeholder="SI / NO / EXFUMADOR")
        self.fa_smoking.grid(row=1, column=0, sticky="ew", padx=(0, 8))

        self.fa_ipa = InputField(g2_epi, label="IPA (Pqte/Año)", placeholder="EJ: 0")
        self.fa_ipa.grid(row=1, column=1, sticky="ew", padx=4)

        self.fa_passive = InputField(g2_epi, label="Fumador pasivo", placeholder="SI / NO")
        self.fa_passive.grid(row=1, column=2, sticky="ew", padx=4)

        self.fa_alcohol = InputField(g2_epi, label="Hábitos alcohólicos", placeholder="NO / OCASIONAL")
        self.fa_alcohol.grid(row=1, column=3, sticky="ew", padx=(8, 0))

        # --- 3. Exámenes Físicos, Funcionales y Observaciones ---
        sec3 = self._create_section_card(
            scroll,
            "3. Exámenes Físicos, Funcionales y Observaciones",
            "Signos vitales respiratorios, evaluación funcional e impresión diagnóstica (IDX).",
        )
        g3_vitals = self._create_grid(sec3, cols=4)
        self.fa_fr = InputField(g3_vitals, label="FR (RPM)", placeholder="EJ: 18")
        self.fa_fr.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 12))

        self.fa_fc = InputField(g3_vitals, label="FC (LPM)", placeholder="EJ: 76")
        self.fa_fc.grid(row=0, column=1, sticky="ew", padx=4, pady=(0, 12))

        self.fa_sato2 = InputField(g3_vitals, label="SatO2 (%)", placeholder="EJ: 98")
        self.fa_sato2.grid(row=0, column=2, sticky="ew", padx=4, pady=(0, 12))

        self.fa_weight = InputField(g3_vitals, label="Peso (KG)", placeholder="EJ: 68")
        self.fa_weight.grid(row=0, column=3, sticky="ew", padx=(8, 0), pady=(0, 12))

        g3_txt = self._create_grid(sec3, cols=2)
        self.fa_functional = self._create_textarea(g3_txt, "Examen funcional", height=64)
        self.fa_functional.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.fa_observations = self._create_textarea(g3_txt, "Observaciones clínicas", height=64)
        self.fa_observations.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        self.fa_idx = InputField(g3_txt, label="Impresión Diagnóstica (IDX)", placeholder="EJ: ASMA BRONQUIAL LEVE")
        self.fa_idx.grid(row=1, column=0, columnspan=2, sticky="ew")

        # --- 4. Estudios Complementarios (3 apartados opcionales) ---
        sec4 = self._create_section_card(
            scroll,
            "4. Estudios Complementarios (Opcionales)",
            "Completa únicamente los apartados disponibles: Rx de Tórax, Espirometría y Laboratorios Preoperatorios.",
        )
        self.fa_studies = self._build_studies_tabs(sec4)

        # --- Barra inferior de acciones ---
        footer = ctk.CTkFrame(scroll, fg_color="transparent")
        footer.pack(fill="x", padx=8, pady=(6, 18))

        self.fa_feedback = ctk.CTkLabel(
            footer,
            text=feedback_msg,
            font=FONTS["small_bold"],
            text_color=COLORS["error"] if is_error else COLORS["success"],
            anchor="w",
        )
        self.fa_feedback.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            footer,
            text="Limpiar formulario",
            height=42,
            width=155,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            hover_color=COLORS["border"],
            text_color=COLORS["text_main"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["button"],
            command=self._render_first_assessment,
        ).pack(side="right", padx=(10, 0))

        PrimaryButton(
            footer,
            text="Guardar Primera Valoración",
            width=230,
            command=self._handle_save_first_assessment,
        ).pack(side="right")

    def _on_fa_birth_selected(self, _date_str: str, age: Optional[int]):
        if age is not None:
            self.fa_age.set(str(age))

    def _handle_save_first_assessment(self):
        patient_data = {
            "name": self.fa_name.get(),
            "idCard": self.fa_id_card.get(),
            "age": self.fa_age.get(),
            "birthDate": self.fa_birth.get(),
            "phone": self.fa_phone.get(),
            "origin": self.fa_origin.get(),
        }
        consultation_data = {
            "reason": self.fa_reason.get(),
            "currentIllness": self._get_text(self.fa_illness),
            "personalHistory": self._get_text(self.fa_personal_hist),
            "surgicalHistory": self._get_text(self.fa_surgical_hist),
            "epidemiology": {
                "occupation": self.fa_occupation.get(),
                "biomassExposure": self.fa_biomass.get(),
                "woodSmoke": self.fa_wood.get(),
                "birdsExposure": self.fa_birds.get(),
                "smoking": self.fa_smoking.get(),
                "ipa": self.fa_ipa.get(),
                "passiveSmoker": self.fa_passive.get(),
                "alcohol": self.fa_alcohol.get(),
            },
            "physicalExam": {
                "fr": self.fa_fr.get(),
                "fc": self.fa_fc.get(),
                "satO2": self.fa_sato2.get(),
                "weight": self.fa_weight.get(),
            },
            "functionalExam": self._get_text(self.fa_functional),
            "observations": self._get_text(self.fa_observations),
            "idx": self.fa_idx.get(),
            **self._extract_studies(self.fa_studies),
            "planning": "",
        }

        ok, message, _patient = PatientService.register_first_assessment(
            patient_data, consultation_data
        )
        if not ok:
            self.fa_feedback.configure(text=message, text_color=COLORS["error"])
            return

        self._render_first_assessment(feedback_msg=message, is_error=False)

    # ==================================================================
    # SUBMÓDULO 2: CONTROL DE PACIENTE (CON FILTRADO PREVIO)
    # ==================================================================
    def _render_control_mode(self, feedback_msg: str = "", is_error: bool = False):
        self._clear_body()

        if self.selected_patient_id is None:
            self._render_patient_selector(feedback_msg=feedback_msg)
        else:
            self._render_control_form(feedback_msg=feedback_msg, is_error=is_error)

    def _render_patient_selector(self, feedback_msg: str = ""):
        card = ctk.CTkFrame(
            self.body_container,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="both", expand=True, padx=32, pady=(0, 28))

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=24, pady=(20, 12))

        ctk.CTkLabel(
            top,
            text="Seleccionar Paciente para Control",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            top,
            text="Filtra por nombre, ID interno o cédula (8 a 9 dígitos) y haz clic sobre el paciente.",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        self.ctrl_search = ctk.CTkEntry(
            top,
            placeholder_text="Buscar por nombre, ID o cédula (ej: 15482910 o María)...",
            height=42,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_main"],
            placeholder_text_color=COLORS["text_secondary"],
            font=FONTS["input"],
        )
        self.ctrl_search.pack(fill="x")
        self.ctrl_search.bind("<KeyRelease>", lambda _e: self._populate_patient_results())

        if feedback_msg:
            ctk.CTkLabel(
                top,
                text=feedback_msg,
                font=FONTS["small_bold"],
                text_color=COLORS["success"],
                anchor="w",
            ).pack(fill="x", pady=(10, 0))

        self.ctrl_results = ctk.CTkScrollableFrame(card, fg_color="transparent", corner_radius=0)
        self.ctrl_results.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        self._populate_patient_results()

    def _populate_patient_results(self):
        for child in self.ctrl_results.winfo_children():
            child.destroy()

        patients = PatientService.list_patients(self.ctrl_search.get())
        if not patients:
            ctk.CTkLabel(
                self.ctrl_results,
                text="No se encontraron pacientes con ese criterio.",
                font=FONTS["subtitle"],
                text_color=COLORS["text_secondary"],
            ).pack(pady=36)
            return

        for p in patients:
            row = ctk.CTkFrame(
                self.ctrl_results,
                fg_color=COLORS["bg_body"],
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color=COLORS["border"],
                cursor="hand2",
            )
            row.pack(fill="x", padx=6, pady=5)

            inner = ctk.CTkFrame(row, fg_color="transparent", cursor="hand2")
            inner.pack(fill="x", padx=16, pady=12)

            left = ctk.CTkFrame(inner, fg_color="transparent", cursor="hand2")
            left.pack(side="left", fill="x", expand=True)

            title = ctk.CTkLabel(
                left,
                text=f"ID #{p['id']}  —  {p['name']}",
                font=FONTS["label"],
                text_color=COLORS["primary_dark"],
                anchor="w",
                cursor="hand2",
            )
            title.pack(fill="x")

            meta = ctk.CTkLabel(
                left,
                text=(
                    f"C.I: {p['idCard']}  •  {p['age']} años  •  {p['origin']}  •  "
                    f"{len(p['consultations'])} consulta(s)"
                ),
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
                anchor="w",
                cursor="hand2",
            )
            meta.pack(fill="x", pady=(2, 0))

            bg, fg = STATUS_STYLES.get(p["status"], ("#f1f5f9", COLORS["text_secondary"]))
            badge = ctk.CTkFrame(inner, fg_color=bg, corner_radius=6, cursor="hand2")
            badge.pack(side="right", padx=(12, 0))

            badge_lbl = ctk.CTkLabel(
                badge,
                text=f"● {p['status']}",
                font=FONTS["tiny_bold"],
                text_color=fg,
                cursor="hand2",
            )
            badge_lbl.pack(padx=10, pady=4)

            for w in (row, inner, left, title, meta, badge, badge_lbl):
                w.bind("<Button-1>", lambda _e, pid=p["id"]: self._select_patient_for_control(pid))

    def _select_patient_for_control(self, patient_id: int):
        self.selected_patient_id = patient_id
        self._render_control_form()

    def _clear_selected_patient(self):
        self.selected_patient_id = None
        self._render_control_mode()

    def _render_control_form(self, feedback_msg: str = "", is_error: bool = False):
        self._clear_body()
        patient = PatientService.get_by_id(self.selected_patient_id)
        if patient is None:
            self.selected_patient_id = None
            self._render_patient_selector()
            return

        scroll = ctk.CTkScrollableFrame(self.body_container, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        # Banner de paciente seleccionado
        banner = ctk.CTkFrame(
            scroll,
            fg_color="#eff6ff",
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color="#bfdbfe",
        )
        banner.pack(fill="x", padx=8, pady=(0, 14))

        b_inner = ctk.CTkFrame(banner, fg_color="transparent")
        b_inner.pack(fill="x", padx=20, pady=14)

        b_info = ctk.CTkFrame(b_inner, fg_color="transparent")
        b_info.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            b_info,
            text=f"Paciente en Control: {patient['name']}  (ID #{patient['id']})",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            b_info,
            text=(
                f"C.I: {patient['idCard']}  •  Edad: {patient['age']} años  •  "
                f"Proveniencia: {patient['origin']}  •  Estado actual: {patient['status']}  •  "
                f"Consultas previas: {len(patient['consultations'])}"
            ),
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        ctk.CTkButton(
            b_inner,
            text="Cambiar paciente",
            width=145,
            height=36,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            border_width=1,
            border_color="#93c5fd",
            font=FONTS["small_bold"],
            command=self._clear_selected_patient,
        ).pack(side="right", padx=(12, 0))

        # --- 1. Nuevo registro de epidemiología ---
        c_sec1 = self._create_section_card(
            scroll,
            "1. Nuevo Registro de Epidemiología",
            "Registra cambios en ocupación, exposición ambiental o hábitos desde la última consulta.",
        )
        cg1 = self._create_grid(c_sec1, cols=4)
        self.ct_occupation = InputField(cg1, label="Ocupación actual", placeholder="SIN CAMBIOS / NUEVA")
        self.ct_occupation.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 6))

        self.ct_biomass = InputField(cg1, label="Exp. laboral / Biomasa", placeholder="SI / NO")
        self.ct_biomass.grid(row=0, column=1, sticky="ew", padx=4, pady=(0, 6))

        self.ct_wood = InputField(cg1, label="Humo de leña / Aves", placeholder="EJ: NO")
        self.ct_wood.grid(row=0, column=2, sticky="ew", padx=4, pady=(0, 6))

        self.ct_smoking = InputField(cg1, label="Tabaquismo / Hábitos", placeholder="EJ: ABANDONO ACTIVO")
        self.ct_smoking.grid(row=0, column=3, sticky="ew", padx=(8, 0), pady=(0, 6))

        # --- 2. Nuevos antecedentes ---
        c_sec2 = self._create_section_card(
            scroll,
            "2. Nuevos Antecedentes (Personales o Quirúrgicos)",
            "Agrega eventos médicos, cirugías o patologías recientes.",
        )
        cg2 = self._create_grid(c_sec2, cols=2)
        self.ct_personal_hist = self._create_textarea(cg2, "Nuevos antecedentes personales", height=62)
        self.ct_personal_hist.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        self.ct_surgical_hist = self._create_textarea(cg2, "Nuevos antecedentes quirúrgicos", height=62)
        self.ct_surgical_hist.grid(row=0, column=1, sticky="ew", padx=(10, 0))

        # --- 3. Exámenes físicos, valoración y observaciones ---
        c_sec3 = self._create_section_card(
            scroll,
            "3. Exámenes Físicos, Valoración y Observaciones",
            "Evolución de signos vitales, examen funcional y observaciones del control.",
        )
        cg3_v = self._create_grid(c_sec3, cols=4)
        self.ct_fr = InputField(cg3_v, label="FR (RPM)", placeholder="EJ: 18")
        self.ct_fr.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 12))

        self.ct_fc = InputField(cg3_v, label="FC (LPM)", placeholder="EJ: 74")
        self.ct_fc.grid(row=0, column=1, sticky="ew", padx=4, pady=(0, 12))

        self.ct_sato2 = InputField(cg3_v, label="SatO2 (%)", placeholder="EJ: 97")
        self.ct_sato2.grid(row=0, column=2, sticky="ew", padx=4, pady=(0, 12))

        self.ct_weight = InputField(cg3_v, label="Peso (KG)", placeholder="EJ: 68")
        self.ct_weight.grid(row=0, column=3, sticky="ew", padx=(8, 0), pady=(0, 12))

        cg3_t = self._create_grid(c_sec3, cols=2)
        self.ct_functional = self._create_textarea(cg3_t, "Examen funcional / Valoración", height=64)
        self.ct_functional.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.ct_observations = self._create_textarea(cg3_t, "Observaciones del control *", height=64)
        self.ct_observations.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        self.ct_idx = InputField(cg3_t, label="Impresión Diagnóstica / Evolución (IDX)", placeholder="EJ: EVOLUCIÓN SATISFACTORIA")
        self.ct_idx.grid(row=1, column=0, columnspan=2, sticky="ew")

        # --- 4. Estudios complementarios opcionales ---
        c_sec4 = self._create_section_card(
            scroll,
            "4. Estudios Complementarios (Opcionales)",
            "Agrega nuevos resultados de Rx de Tórax, Espirometría o Laboratorios si aplica.",
        )
        self.ct_studies = self._build_studies_tabs(c_sec4)

        # --- 5. Planificación y Estado del Paciente ---
        c_sec5 = self._create_section_card(
            scroll,
            "5. Planificación del Paciente y Estado Clínico",
            "Define el tratamiento, próxima indicación y actualiza el estado del paciente.",
        )
        cg5 = self._create_grid(c_sec5, cols=3)
        self.ct_planning = self._create_textarea(cg5, "Planificación / Tratamiento e indicaciones", height=74)
        self.ct_planning.grid(row=0, column=0, columnspan=2, sticky="ew", padx=(0, 12))

        self.ct_status_menu = SelectField(
            cg5,
            values=PATIENT_STATUSES,
            label="Estado del paciente",
            height=42,
        )
        self.ct_status_menu.set(patient["status"])
        self.ct_status_menu.grid(row=0, column=2, sticky="new", padx=(8, 0))

        # Barra inferior de acciones
        footer = ctk.CTkFrame(scroll, fg_color="transparent")
        footer.pack(fill="x", padx=8, pady=(6, 18))

        self.ct_feedback = ctk.CTkLabel(
            footer,
            text=feedback_msg,
            font=FONTS["small_bold"],
            text_color=COLORS["error"] if is_error else COLORS["success"],
            anchor="w",
        )
        self.ct_feedback.pack(side="left", fill="x", expand=True)

        PrimaryButton(
            footer,
            text="Guardar Control de Paciente",
            width=230,
            command=self._handle_save_control,
        ).pack(side="right")

    def _handle_save_control(self):
        control_data = {
            "epidemiology": {
                "occupation": self.ct_occupation.get(),
                "biomassExposure": self.ct_biomass.get(),
                "woodSmoke": self.ct_wood.get(),
                "smoking": self.ct_smoking.get(),
            },
            "personalHistory": self._get_text(self.ct_personal_hist),
            "surgicalHistory": self._get_text(self.ct_surgical_hist),
            "physicalExam": {
                "fr": self.ct_fr.get(),
                "fc": self.ct_fc.get(),
                "satO2": self.ct_sato2.get(),
                "weight": self.ct_weight.get(),
            },
            "functionalExam": self._get_text(self.ct_functional),
            "observations": self._get_text(self.ct_observations),
            "idx": self.ct_idx.get(),
            **self._extract_studies(self.ct_studies),
            "planning": self._get_text(self.ct_planning),
        }
        new_status = self.ct_status_menu.get()

        ok, message, _updated = PatientService.register_control(
            patient_id=self.selected_patient_id,
            control_data=control_data,
            new_status=new_status,
        )
        if not ok:
            self.ct_feedback.configure(text=message, text_color=COLORS["error"])
            return

        self._render_control_form(feedback_msg=message, is_error=False)

    # ==================================================================
    # COMPONENTES AUXILIARES REUTILIZABLES (TARJETAS, TEXTAREA, ESTUDIOS)
    # ==================================================================
    def _create_section_card(self, parent, title: str, subtitle: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", padx=8, pady=(0, 14))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=22, pady=18)

        ctk.CTkLabel(
            inner,
            text=title,
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            inner,
            text=subtitle,
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 14))

        return inner

    @staticmethod
    def _create_grid(parent, cols: int) -> ctk.CTkFrame:
        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(fill="x")
        for col in range(cols):
            grid.grid_columnconfigure(col, weight=1, uniform=f"g{cols}")
        return grid

    @staticmethod
    def _create_textarea(parent, label: str, height: int = 68) -> ctk.CTkFrame:
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        ctk.CTkLabel(
            wrapper,
            text=label,
            font=FONTS["label"],
            text_color=COLORS["text_main"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        box = ctk.CTkTextbox(
            wrapper,
            height=height,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_main"],
            font=FONTS["input"],
        )
        box.pack(fill="x")
        wrapper.textbox = box
        return wrapper

    @staticmethod
    def _get_text(textarea_wrapper: ctk.CTkFrame) -> str:
        return textarea_wrapper.textbox.get("1.0", "end").strip()

    def _build_studies_tabs(self, parent) -> dict:
        """Crea las 3 pestañas opcionales: Rx de Tórax, Espirometría y Laboratorios Preoperatorios."""
        tabs = ctk.CTkTabview(
            parent,
            height=210,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            segmented_button_fg_color=COLORS["border"],
            segmented_button_selected_color=COLORS["primary"],
            segmented_button_selected_hover_color=COLORS["primary_dark"],
            segmented_button_unselected_color=COLORS["border"],
            segmented_button_unselected_hover_color="#cbd5e1",
            text_color=COLORS["text_main"],
        )
        tabs.pack(fill="x")

        t_rx = tabs.add("Rx de Tórax")
        t_spiro = tabs.add("Espirometría")
        t_labs = tabs.add("Laboratorios Preop.")

        # Tab 1: Rx de Tórax
        rx_g = self._create_grid(t_rx, cols=2)
        rx_date = DatePickerField(rx_g, label="Fecha del estudio", placeholder="DD/MM/AAAA")
        rx_date.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=(4, 10))

        rx_normal = SelectField(
            rx_g,
            values=["NO ESPECIFICADO", "SI", "NO"],
            label="¿Resultado normal?",
            height=42,
        )
        rx_normal.set("NO ESPECIFICADO")
        rx_normal.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=(4, 10))

        rx_findings = self._create_textarea(rx_g, "Hallazgos / Descripción de placa Rx", height=64)
        rx_findings.grid(row=1, column=0, columnspan=2, sticky="ew")

        # Tab 2: Espirometría
        sp_g = self._create_grid(t_spiro, cols=2)
        sp_date = DatePickerField(sp_g, label="Fecha de espirometría", placeholder="DD/MM/AAAA")
        sp_date.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=(4, 10))

        sp_result = self._create_textarea(sp_g, "Resultados y valores (FEV1, FVC, patrón)", height=84)
        sp_result.grid(row=1, column=0, columnspan=2, sticky="ew")

        # Tab 3: Laboratorios Preoperatorios (campos de INFORME MEDICO DE NEUMONOLOGIA.docx)
        lab_g = self._create_grid(t_labs, cols=4)
        lab_specs = [
            ("leuc", "LEUC"), ("neut", "NEUT (%)"), ("linf", "LINF (%)"), ("hb", "HB"),
            ("hcto", "HCTO (%)"), ("plaq", "PLAQ"), ("tp", "TP (SEG)"), ("tpt", "TPT (SEG)"),
            ("glic", "GLIC (MG/DL)"), ("urea", "UREA"), ("creat", "CREAT"), ("vih", "VIH / VDRL"),
        ]
        lab_fields = {}
        for idx, (key, label) in enumerate(lab_specs):
            r, c = divmod(idx, 4)
            pad_x = (0, 6) if c == 0 else ((6, 0) if c == 3 else (3, 3))
            f = InputField(lab_g, label=label, placeholder="—")
            f.grid(row=r, column=c, sticky="ew", padx=pad_x, pady=(2, 6))
            lab_fields[key] = f

        return {
            "rx_date": rx_date,
            "rx_normal": rx_normal,
            "rx_findings": rx_findings,
            "sp_date": sp_date,
            "sp_result": sp_result,
            "labs": lab_fields,
        }

    def _extract_studies(self, refs: dict) -> dict:
        """Extrae solo los apartados de estudios complementarios que tengan datos."""
        studies = {}

        rx_date = refs["rx_date"].get()
        rx_normal = refs["rx_normal"].get()
        rx_findings = self._get_text(refs["rx_findings"])
        if rx_date or rx_findings or rx_normal != "NO ESPECIFICADO":
            studies["rxThorax"] = {
                "date": rx_date,
                "normal": rx_normal,
                "findings": rx_findings,
            }

        sp_date = refs["sp_date"].get()
        sp_result = self._get_text(refs["sp_result"])
        if sp_date or sp_result:
            studies["spirometry"] = {
                "date": sp_date,
                "result": sp_result,
            }

        labs_out = {k: field.get() for k, field in refs["labs"].items() if field.get()}
        if labs_out:
            studies["labs"] = labs_out

        return studies
