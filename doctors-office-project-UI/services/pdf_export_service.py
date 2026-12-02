# services/pdf_export_service.py
from datetime import datetime
from typing import Optional
from fpdf import FPDF

from config.settings import ASSETS_DIR
from services.patient_service import PatientService
from services.user_service import PERMISSIONS_LABELS, UserService


NAVY = (39, 64, 139)       # #27408b
ROYAL = (65, 105, 225)     # #4169e1
LIGHT_BG = (241, 245, 249) # #f1f5f9
TINT_BG = (239, 246, 255)  # #eff6ff
BORDER = (203, 213, 225)   # #cbd5e1
TEXT_MAIN = (26, 30, 46)   # #1a1e2e
TEXT_MUTED = (100, 116, 139)


def _safe(text: object) -> str:
    """Normaliza caracteres Unicode no soportados por Helvetica Latin-1 para evitar errores."""
    if text is None:
        return "-"
    s = str(text)
    replacements = {
        "—": "-",
        "–": "-",
        "•": "*",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "✓": "OK",
        "✕": "X",
        "●": "*",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    return s.encode("latin-1", errors="replace").decode("latin-1")


class _MedicalReportPDF(FPDF):
    def __init__(self, report_title: str):
        super().__init__(orientation="P", unit="mm", format="Letter")
        self.report_title = report_title
        self.set_auto_page_break(auto=True, margin=18)
        self.alias_nb_pages()

    def header(self):
        # Barra superior corporativa
        self.set_fill_color(*NAVY)
        self.rect(0, 0, self.w, 26, style="F")

        logo_path = ASSETS_DIR / "logo.png"
        text_x = 14
        if logo_path.exists():
            try:
                self.image(str(logo_path), x=12, y=3.5, h=19)
                text_x = 35
            except Exception:
                text_x = 14

        self.set_xy(text_x, 5)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 13)
        self.cell(0, 6, _safe("HISTORIA CLÍNICA DE NEUMONOLOGÍA"), new_x="LMARGIN", new_y="NEXT")

        self.set_x(text_x)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(191, 219, 254)
        self.cell(
            0,
            5,
            _safe(f"Consultorio de la Dra. Alice  |  {self.report_title}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )

        self.set_xy(text_x, 17)
        self.set_font("Helvetica", "", 8)
        now = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.cell(0, 5, _safe(f"Emitido el: {now}"), new_x="LMARGIN", new_y="NEXT")

        self.set_y(31)

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(*BORDER)
        self.line(14, self.get_y(), self.w - 14, self.get_y())
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*TEXT_MUTED)
        self.cell(
            0,
            8,
            _safe(f"Consultorio de Neumonología Dra. Alice  |  Documento Clínico  |  Página {self.page_no()} de {{nb}}"),
            align="C",
        )

    def section_title(self, title: str):
        self.ln(2)
        self.set_fill_color(*TINT_BG)
        self.set_draw_color(*ROYAL)
        self.set_text_color(*NAVY)
        self.set_font("Helvetica", "B", 9.5)
        self.cell(0, 6.5, _safe(f"  {title}"), border="L", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

    def kv_line(self, label: str, value: str):
        self.set_font("Helvetica", "B", 8.5)
        self.set_text_color(*NAVY)
        self.write(5, _safe(f"{label}: "))
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(*TEXT_MAIN)
        self.write(5, _safe(value or "-"))
        self.ln(5.5)

    def text_block(self, label: str, value: str):
        self.set_font("Helvetica", "B", 8.5)
        self.set_text_color(*NAVY)
        self.cell(0, 5, _safe(f"{label}:"), new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(*TEXT_MAIN)
        self.multi_cell(0, 4.8, _safe(value or "-"))
        self.ln(1.5)


class PdfExportService:
    """Genera reportes médicos profesionales en PDF siguiendo INFORME MEDICO DE NEUMONOLOGIA.docx."""

    @classmethod
    def export_patient_pdf(
        cls,
        patient_id: int,
        report_type: str,
        output_path: str,
        consultation_id: Optional[int] = None,
    ) -> tuple[bool, str]:
        patient = PatientService.get_by_id(patient_id)
        if patient is None:
            return False, "Paciente no encontrado."

        selected = PatientService._resolve_consultations(patient, consultation_id)
        target = selected[-1] if selected else {}

        pdf = _MedicalReportPDF(report_title=report_type)
        pdf.set_margins(14, 31, 14)
        pdf.add_page()

        # Bloque de identificación del paciente (formato INFORME MEDICO DE NEUMONOLOGIA.docx)
        cls._render_patient_header_box(pdf, patient, target, consultation_id)

        if report_type == "RESUMEN ADMINISTRATIVO / MORBILIDAD":
            cls._render_admin_summary(pdf, patient, target)
        elif report_type == "HISTORIAL CRONOLÓGICO DE CONSULTAS":
            cls._render_chronological_history(pdf, selected)
        else:
            cls._render_pneumology_report(pdf, target)

        cls._render_signature_block(pdf)
        pdf.output(output_path)
        return True, f"PDF exportado correctamente en: {output_path}"

    @classmethod
    def export_users_pdf(cls, output_path: str) -> tuple[bool, str]:
        """Genera un reporte profesional en PDF con todos los usuarios, roles, estados y permisos."""
        users = UserService.list_users()
        total = len(users)
        activos = sum(1 for u in users if u.get("status") == "ACTIVO")
        inactivos = total - activos

        pdf = _MedicalReportPDF(report_title="REPORTE DE USUARIOS DEL SISTEMA")
        pdf.set_margins(14, 31, 14)
        pdf.add_page()

        # Cuadro de resumen general
        pdf.set_fill_color(*LIGHT_BG)
        pdf.set_draw_color(*BORDER)
        y0 = pdf.get_y()
        pdf.rect(14, y0, pdf.w - 28, 14, style="DF")
        pdf.set_xy(18, y0 + 4)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*NAVY)
        pdf.cell(60, 6, _safe(f"TOTAL USUARIOS: {total}"))
        pdf.set_text_color(22, 163, 74)
        pdf.cell(60, 6, _safe(f"ACTIVOS: {activos}"))
        pdf.set_text_color(*TEXT_MUTED)
        pdf.cell(0, 6, _safe(f"INACTIVOS: {inactivos}"), align="R")
        pdf.set_y(y0 + 18)

        pdf.section_title("DETALLE DE CUENTAS REGISTRADAS Y PERMISOS")

        for idx, u in enumerate(users, start=1):
            perms = [PERMISSIONS_LABELS.get(p, p) for p in u.get("permissions", [])]
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*ROYAL)
            pdf.cell(
                0,
                5.5,
                _safe(f"{idx}. {u['name']}  -  {u['role']}  [{u.get('status', 'ACTIVO')}]"),
                new_x="LMARGIN",
                new_y="NEXT",
            )
            pdf.kv_line(
                "Identificación",
                f"C.I: {u['idCard']}  |  Correo: {u['email']}  |  Tel: {u.get('phone') or '-'}",
            )
            pdf.kv_line(
                "Área y Registro",
                f"Especialidad: {u.get('specialty') or '-'}  |  Código: {u.get('license') or '-'}  |  Alta: {u.get('registeredAt') or '-'}",
            )
            pdf.text_block(
                f"Permisos asignados ({len(perms)})",
                ", ".join(perms) if perms else "NINGUNO",
            )
            pdf.set_draw_color(*BORDER)
            pdf.line(14, pdf.get_y(), pdf.w - 14, pdf.get_y())
            pdf.ln(3)

        cls._render_signature_block(pdf)
        pdf.output(output_path)
        return True, f"Reporte de usuarios PDF exportado en: {output_path}"

    @classmethod
    def export_general_morbidity_pdf(
        cls,
        output_path: str,
        status_filter: str = "TODOS",
    ) -> tuple[bool, str]:
        """Genera un reporte consolidado en PDF de historias clínicas y morbilidad."""
        all_patients = PatientService.list_patients()
        patients = (
            all_patients
            if status_filter == "TODOS"
            else [p for p in all_patients if p["status"] == status_filter]
        )

        activos = sum(1 for p in all_patients if p["status"] == "ACTIVO")
        recuperados = sum(1 for p in all_patients if p["status"] == "RECUPERADO")
        deshabilitados = sum(1 for p in all_patients if p["status"] == "DESHABILITADO")

        pdf = _MedicalReportPDF(
            report_title=f"REPORTE GENERAL DE HISTORIAS Y MORBILIDAD ({status_filter})"
        )
        pdf.set_margins(14, 31, 14)
        pdf.add_page()

        # Cuadro de métricas globales
        pdf.set_fill_color(*LIGHT_BG)
        pdf.set_draw_color(*BORDER)
        y0 = pdf.get_y()
        pdf.rect(14, y0, pdf.w - 28, 14, style="DF")
        pdf.set_xy(18, y0 + 4)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_text_color(22, 163, 74)
        pdf.cell(45, 6, _safe(f"ACTIVOS: {activos}"))
        pdf.set_text_color(*NAVY)
        pdf.cell(52, 6, _safe(f"RECUPERADOS: {recuperados}"))
        pdf.set_text_color(*TEXT_MUTED)
        pdf.cell(52, 6, _safe(f"DESHABILITADOS: {deshabilitados}"))
        pdf.set_text_color(*ROYAL)
        pdf.cell(0, 6, _safe(f"MOSTRADOS: {len(patients)}"), align="R")
        pdf.set_y(y0 + 18)

        pdf.section_title("LISTADO DE EXPEDIENTES CLÍNICOS")
        if not patients:
            pdf.text_block("Aviso", "No existen expedientes para el filtro seleccionado.")
        else:
            for idx, p in enumerate(patients, start=1):
                last_idx = p["consultations"][-1].get("idx", "-") if p["consultations"] else "-"
                pdf.set_font("Helvetica", "B", 9)
                pdf.set_text_color(*ROYAL)
                pdf.cell(
                    0,
                    5.5,
                    _safe(f"{idx}. [ID #{p['id']}] {p['name']}  -  C.I: {p['idCard']}  [{p['status']}]"),
                    new_x="LMARGIN",
                    new_y="NEXT",
                )
                pdf.kv_line(
                    "Datos",
                    f"Edad: {p['age']} años  |  Proveniencia: {p.get('origin') or '-'}  |  "
                    f"Consultas: {len(p['consultations'])}  |  Últ. mod.: {p.get('updatedAt') or '-'}",
                )
                pdf.kv_line("Último IDX", last_idx)
                pdf.set_draw_color(*BORDER)
                pdf.line(14, pdf.get_y(), pdf.w - 14, pdf.get_y())
                pdf.ln(3)

        cls._render_signature_block(pdf)
        pdf.output(output_path)
        return True, f"Reporte general PDF exportado en: {output_path}"

    @staticmethod
    def _render_patient_header_box(
        pdf: _MedicalReportPDF,
        patient: dict,
        target: dict,
        consultation_id: Optional[int],
    ):
        pdf.set_fill_color(*LIGHT_BG)
        pdf.set_draw_color(*BORDER)
        y0 = pdf.get_y()
        pdf.rect(14, y0, pdf.w - 28, 24, style="DF")

        pdf.set_xy(17, y0 + 2.5)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(*NAVY)
        pdf.cell(125, 5, _safe(f"PACIENTE: {patient['name']}  (ID #{patient['id']})"))
        pdf.cell(0, 5, _safe(f"EDAD: {patient['age']} AÑOS"), align="R", new_x="LMARGIN", new_y="NEXT")

        pdf.set_x(17)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(*TEXT_MAIN)
        pdf.cell(62, 5, _safe(f"C.I: {patient['idCard']}"))
        pdf.cell(63, 5, _safe(f"TELÉF. CEL: {patient.get('phone') or '-'}"))
        fecha_ref = target.get("date") or patient.get("registeredAt") or "-"
        pdf.cell(0, 5, _safe(f"FECHA CONSULTA: {fecha_ref}"), align="R", new_x="LMARGIN", new_y="NEXT")

        pdf.set_x(17)
        pdf.cell(95, 5, _safe(f"PROVENIENCIA: {patient.get('origin') or '-'}"))
        pdf.cell(0, 5, _safe(f"ESTADO: {patient['status']}"), align="R", new_x="LMARGIN", new_y="NEXT")

        pdf.set_x(17)
        pdf.set_font("Helvetica", "", 7.8)
        pdf.set_text_color(*TEXT_MUTED)
        scope = (
            f"Consulta seleccionada: #{target.get('id')} ({target.get('type', '-')})"
            if consultation_id is not None and target
            else f"Total consultas en expediente: {len(patient.get('consultations', []))}"
        )
        pdf.cell(95, 4.5, _safe(scope))
        pdf.cell(0, 4.5, _safe(f"ÚLT. MODIFICACIÓN: {patient.get('updatedAt') or '-'}"), align="R")

        pdf.set_y(y0 + 27)

    @staticmethod
    def _render_vitals_table(pdf: _MedicalReportPDF, pe: dict):
        col_w = (pdf.w - 28) / 4
        headers = ["FR (RPM)", "FC (LPM)", "SatO2 (%)", "PESO (KG)"]
        values = [
            pe.get("fr") or "-",
            pe.get("fc") or "-",
            pe.get("satO2") or "-",
            pe.get("weight") or "-",
        ]

        pdf.set_fill_color(*LIGHT_BG)
        pdf.set_draw_color(*BORDER)
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_text_color(*NAVY)
        for h in headers:
            pdf.cell(col_w, 6, _safe(h), border=1, align="C", fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(*TEXT_MAIN)
        for v in values:
            pdf.cell(col_w, 6.5, _safe(v), border=1, align="C")
        pdf.ln(8)

    @classmethod
    def _render_pneumology_report(cls, pdf: _MedicalReportPDF, c: dict):
        if not c:
            pdf.text_block("Aviso", "No hay consultas registradas para este paciente.")
            return

        epi = c.get("epidemiology", {})
        pe = c.get("physicalExam", {})

        pdf.section_title(f"ANAMNESIS Y ANTECEDENTES  ({c.get('type', 'CONSULTA')} #{c.get('id', '')})")
        pdf.text_block("MOTIVO DE VALORACIÓN", c.get("reason") or "CONTROL EVOLUTIVO")
        if c.get("currentIllness"):
            pdf.text_block("ENFERMEDAD ACTUAL", c.get("currentIllness"))
        pdf.text_block("ANTECEDENTES PERSONALES", c.get("personalHistory") or "SIN ANTECEDENTES REGISTRADOS")
        pdf.text_block(
            "ANTECEDENTES QUIRÚRGICOS Y ANESTÉSICOS",
            c.get("surgicalHistory") or "NO REFIERE",
        )

        pdf.section_title("EPIDEMIOLÓGICOS Y HÁBITOS")
        pdf.kv_line(
            "EPIDEMIOLÓGICOS",
            f"OCUPACIÓN: {epi.get('occupation', '-')}  |  BIOMASA/LABORAL: {epi.get('biomassExposure', '-')}  |  "
            f"HUMO DE LEÑA: {epi.get('woodSmoke', '-')}  |  AVES: {epi.get('birdsExposure', '-')}",
        )
        pdf.kv_line(
            "HÁBITOS",
            f"TABAQUISMO: {epi.get('smoking', '-')}  |  IPA: {epi.get('ipa', '-')}  |  "
            f"FUMADOR PASIVO: {epi.get('passiveSmoker', '-')}  |  ALCOHÓLICOS: {epi.get('alcohol', '-')}",
        )

        pdf.section_title("EXAMEN FÍSICO Y FUNCIONAL")
        cls._render_vitals_table(pdf, pe)
        pdf.text_block("EXAMEN FUNCIONAL", c.get("functionalExam") or "-")
        pdf.text_block("OBSERVACIONES CLÍNICAS", c.get("observations") or "-")

        # Estudios complementarios (solo los que fueron registrados)
        rx = c.get("rxThorax")
        sp = c.get("spirometry")
        labs = c.get("labs")
        if rx or sp or labs:
            pdf.section_title("ESTUDIOS COMPLEMENTARIOS")
            if rx:
                pdf.text_block(
                    f"RX DE TÓRAX  (FECHA: {rx.get('date') or '-'}  |  NORMAL: {rx.get('normal') or '-'})",
                    rx.get("findings") or "-",
                )
            if sp:
                pdf.text_block(
                    f"ESPIROMETRÍA  (FECHA: {sp.get('date') or '-'})",
                    sp.get("result") or "-",
                )
            if labs:
                lab_text = "   |   ".join(f"{k.upper()}: {v}" for k, v in labs.items())
                pdf.text_block("LABORATORIOS PREOPERATORIOS", lab_text)

        pdf.section_title("IMPRESIÓN DIAGNÓSTICA Y PLANIFICACIÓN")
        pdf.text_block("IDX", c.get("idx") or "SIN DIAGNÓSTICO REGISTRADO")
        pdf.text_block("PLANIFICACIÓN / TRATAMIENTO", c.get("planning") or "SIN INDICACIONES REGISTRADAS")

    @classmethod
    def _render_chronological_history(cls, pdf: _MedicalReportPDF, consultations: list[dict]):
        pdf.section_title(f"HISTORIAL CRONOLÓGICO ({len(consultations)} CONSULTA(S))")
        if not consultations:
            pdf.text_block("Aviso", "No existen consultas registradas.")
            return

        for c in consultations:
            pe = c.get("physicalExam", {})
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*ROYAL)
            pdf.cell(
                0,
                6,
                _safe(f"#{c.get('id', '')}  {c.get('type', 'CONSULTA')}  -  Fecha: {c.get('date', '-')}"),
                new_x="LMARGIN",
                new_y="NEXT",
            )
            cls._render_vitals_table(pdf, pe)
            if c.get("reason"):
                pdf.kv_line("Motivo", c["reason"])
            pdf.kv_line("Observaciones", c.get("observations") or "-")
            pdf.kv_line("IDX", c.get("idx") or "-")
            pdf.kv_line("Planificación", c.get("planning") or "-")
            if c.get("rxThorax"):
                rx = c["rxThorax"]
                pdf.kv_line("Rx de Tórax", f"({rx.get('date') or '-'} | Normal: {rx.get('normal') or '-'}) {rx.get('findings') or '-'}")
            if c.get("spirometry"):
                sp = c["spirometry"]
                pdf.kv_line("Espirometría", f"({sp.get('date') or '-'}) {sp.get('result') or '-'}")
            pdf.set_draw_color(*BORDER)
            pdf.line(14, pdf.get_y() + 1, pdf.w - 14, pdf.get_y() + 1)
            pdf.ln(4)

    @staticmethod
    def _render_admin_summary(pdf: _MedicalReportPDF, patient: dict, target: dict):
        pdf.section_title("RESUMEN ADMINISTRATIVO Y MORBILIDAD")
        pdf.kv_line("Fecha de ingreso", patient.get("registeredAt") or "-")
        pdf.kv_line("Última modificación", patient.get("updatedAt") or "-")
        pdf.kv_line("Total de consultas registradas", str(len(patient.get("consultations", []))))
        pdf.kv_line("Consulta de referencia", f"#{target.get('id', '-')} ({target.get('date', '-')} - {target.get('type', '-')})")
        pdf.text_block("Impresión Diagnóstica (IDX)", target.get("idx") or "NO REGISTRADA")
        pdf.text_block("Planificación vigente", target.get("planning") or "NO REGISTRADA")

    @staticmethod
    def _render_signature_block(pdf: _MedicalReportPDF):
        if pdf.get_y() > 235:
            pdf.add_page()
        pdf.ln(10)
        cx = pdf.w / 2
        pdf.set_draw_color(*NAVY)
        pdf.line(cx - 38, pdf.get_y(), cx + 38, pdf.get_y())
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*NAVY)
        pdf.cell(0, 5, _safe("Dra. Alice Mendoza"), align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*TEXT_MUTED)
        pdf.cell(0, 4.5, _safe("Médico Neumonólogo  |  MPPS-48219"), align="C")
