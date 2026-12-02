# services/appointment_service.py
from copy import deepcopy
from datetime import date, datetime, timedelta
from typing import Optional

from components.date_picker import parse_date


APPOINTMENT_STATUSES = ["PROGRAMADA", "COMPLETADA", "CANCELADA"]


def _fmt(d: date) -> str:
    return d.strftime("%d/%m/%Y")


class AppointmentService:
    """
    Servicio demo para el Módulo de Control de Citas (SchApp / DetSchApp):
    - Bloques horarios de trabajo dinámicos (agregables y eliminables).
    - Validación de disponibilidad en tiempo real (evita solapamientos).
    - Citas vinculadas a pacientes registrados o pacientes aún no registrados.
    - Recordatorios automáticos a 1 día, 15 días y 1 mes antes de cada cita.
    """

    _time_blocks: list[str] = [
        "08:00 - 09:00",
        "09:00 - 10:00",
        "10:00 - 11:00",
        "11:00 - 12:00",
        "14:00 - 15:00",
        "15:00 - 16:00",
        "16:00 - 17:00",
    ]

    _appointments: list[dict] = []
    _initialized: bool = False

    @classmethod
    def _ensure_demo_data(cls):
        if cls._initialized:
            return
        cls._initialized = True
        today = date.today()
        cls._appointments = [
            {
                "id": 1,
                "date": _fmt(today),
                "timeBlock": "09:00 - 10:00",
                "patientId": 1,
                "patientName": "MARÍA FERNANDA GÓMEZ",
                "isRegistered": True,
                "description": "CONTROL DE ASMA Y REVISIÓN DE ESPIROMETRÍA",
                "status": "PROGRAMADA",
            },
            {
                "id": 2,
                "date": _fmt(today + timedelta(days=1)),
                "timeBlock": "10:00 - 11:00",
                "patientId": 4,
                "patientName": "ROBERTO ENRIQUE MÉNDEZ",
                "isRegistered": True,
                "description": "CONTROL POST-NEUMONÍA Y REVISIÓN DE RX DE TÓRAX",
                "status": "PROGRAMADA",
            },
            {
                "id": 3,
                "date": _fmt(today + timedelta(days=15)),
                "timeBlock": "08:00 - 09:00",
                "patientId": 2,
                "patientName": "CARLOS ALBERTO RAMÍREZ",
                "isRegistered": True,
                "description": "SEGUIMIENTO EPOC GOLD II Y AJUSTE DE BRONCODILATADOR",
                "status": "PROGRAMADA",
            },
            {
                "id": 4,
                "date": _fmt(today + timedelta(days=30)),
                "timeBlock": "14:00 - 15:00",
                "patientId": None,
                "patientName": "PEDRO LUIS CASTRO",
                "isRegistered": False,
                "description": "PRIMERA VALORACIÓN POR TOS CRÓNICA (PACIENTE NUEVO)",
                "status": "PROGRAMADA",
            },
            {
                "id": 5,
                "date": _fmt(today),
                "timeBlock": "11:00 - 12:00",
                "patientId": 6,
                "patientName": "LUIS EDUARDO PERDOMO",
                "isRegistered": True,
                "description": "CONTROL DE ASMA MODERADA Y REVISIÓN DE TÉCNICA INHALATORIA",
                "status": "PROGRAMADA",
            },
            {
                "id": 6,
                "date": _fmt(today),
                "timeBlock": "15:00 - 16:00",
                "patientId": 8,
                "patientName": "VALERIA SOFÍA CASTELLANOS",
                "isRegistered": True,
                "description": "EVALUACIÓN DE RESPUESTA A MONTELUKAST Y ESPIROMETRÍA",
                "status": "PROGRAMADA",
            },
            {
                "id": 7,
                "date": _fmt(today + timedelta(days=1)),
                "timeBlock": "14:00 - 15:00",
                "patientId": 10,
                "patientName": "CARMEN CECILIA MORA",
                "isRegistered": True,
                "description": "REVISIÓN PRIORITARIA DE TACAR DE TÓRAX (INTERSTICIAL)",
                "status": "PROGRAMADA",
            },
            {
                "id": 8,
                "date": _fmt(today + timedelta(days=5)),
                "timeBlock": "09:00 - 10:00",
                "patientId": 12,
                "patientName": "HÉCTOR MANUEL VARGAS",
                "isRegistered": True,
                "description": "ENTREGA DE RESULTADOS DE POLISOMNOGRAFÍA (SAOS)",
                "status": "PROGRAMADA",
            },
            {
                "id": 9,
                "date": _fmt(today + timedelta(days=15)),
                "timeBlock": "10:00 - 11:00",
                "patientId": 15,
                "patientName": "DANIELA PATRICIA ROJAS",
                "isRegistered": True,
                "description": "CONTROL A 15 DÍAS CON ESPIROMETRÍA CON BRONCODILATADOR",
                "status": "PROGRAMADA",
            },
        ]

    # ------------------------------------------------------------------
    # BLOQUES DE TIEMPO DINÁMICOS
    # ------------------------------------------------------------------
    @classmethod
    def get_time_blocks(cls) -> list[str]:
        cls._ensure_demo_data()
        return list(cls._time_blocks)

    @classmethod
    def add_time_block(cls, block_str: str) -> tuple[bool, str]:
        cls._ensure_demo_data()
        cleaned = block_str.strip().upper()
        if not cleaned or "-" not in cleaned:
            return False, "Usa el formato HH:MM - HH:MM (ej: 17:00 - 18:00)."
        if cleaned in cls._time_blocks:
            return False, "Ese bloque horario ya existe."
        cls._time_blocks.append(cleaned)
        cls._time_blocks.sort()
        return True, f"Bloque {cleaned} agregado al horario."

    @classmethod
    def remove_time_block(cls, block_str: str) -> tuple[bool, str]:
        cls._ensure_demo_data()
        if block_str not in cls._time_blocks:
            return False, "Bloque horario no encontrado."
        if len(cls._time_blocks) <= 1:
            return False, "Debe existir al menos un bloque horario activo."
        cls._time_blocks.remove(block_str)
        return True, f"Bloque {block_str} eliminado del horario."

    # ------------------------------------------------------------------
    # CONSULTA Y VALIDACIÓN DE DISPONIBILIDAD
    # ------------------------------------------------------------------
    @classmethod
    def list_all(cls) -> list[dict]:
        cls._ensure_demo_data()
        return [deepcopy(a) for a in cls._appointments]

    @classmethod
    def list_by_date(cls, date_str: str) -> list[dict]:
        cls._ensure_demo_data()
        return [
            deepcopy(a)
            for a in cls._appointments
            if a["date"] == date_str.strip() and a["status"] != "CANCELADA"
        ]

    @classmethod
    def get_dates_with_appointments(cls, year: int, month: int) -> set[int]:
        """Devuelve los días del mes que tienen al menos una cita activa."""
        cls._ensure_demo_data()
        days = set()
        for a in cls._appointments:
            if a["status"] == "CANCELADA":
                continue
            d = parse_date(a["date"])
            if d and d.year == year and d.month == month:
                days.add(d.day)
        return days

    @classmethod
    def is_slot_available(
        cls,
        date_str: str,
        time_block: str,
        exclude_id: Optional[int] = None,
    ) -> bool:
        cls._ensure_demo_data()
        for a in cls._appointments:
            if a["id"] == exclude_id or a["status"] == "CANCELADA":
                continue
            if a["date"] == date_str.strip() and a["timeBlock"] == time_block.strip():
                return False
        return True

    # ------------------------------------------------------------------
    # AGENDAR, REAGENDAR, ESTADO Y ELIMINAR
    # ------------------------------------------------------------------
    @classmethod
    def create_appointment(cls, data: dict) -> tuple[bool, str, Optional[dict]]:
        cls._ensure_demo_data()
        date_str = data.get("date", "").strip()
        time_block = data.get("timeBlock", "").strip()
        patient_name = data.get("patientName", "").strip().upper()
        description = data.get("description", "").strip().upper()
        patient_id = data.get("patientId")

        if not parse_date(date_str):
            return False, "Selecciona una fecha válida (DD/MM/AAAA).", None
        if not time_block:
            return False, "Selecciona un bloque horario.", None
        if not patient_name:
            return False, "Indica el paciente (registrado o nombre de paciente nuevo).", None
        if not cls.is_slot_available(date_str, time_block):
            return False, f"El bloque {time_block} del {date_str} ya está ocupado.", None

        new_id = max((a["id"] for a in cls._appointments), default=0) + 1
        app = {
            "id": new_id,
            "date": date_str,
            "timeBlock": time_block,
            "patientId": patient_id,
            "patientName": patient_name,
            "isRegistered": patient_id is not None,
            "description": description or "CONSULTA DE NEUMONOLOGÍA",
            "status": "PROGRAMADA",
        }
        cls._appointments.append(app)
        return True, f"Cita #{new_id} agendada para el {date_str} ({time_block}).", deepcopy(app)

    @classmethod
    def reschedule_appointment(
        cls,
        app_id: int,
        new_date: str,
        new_block: str,
        description: Optional[str] = None,
    ) -> tuple[bool, str, Optional[dict]]:
        cls._ensure_demo_data()
        target = next((a for a in cls._appointments if a["id"] == app_id), None)
        if target is None:
            return False, "Cita no encontrada.", None

        if not parse_date(new_date):
            return False, "La nueva fecha no es válida (DD/MM/AAAA).", None
        if not cls.is_slot_available(new_date, new_block, exclude_id=app_id):
            return False, f"El bloque {new_block} del {new_date} ya está ocupado.", None

        target["date"] = new_date.strip()
        target["timeBlock"] = new_block.strip()
        if description is not None and description.strip():
            target["description"] = description.strip().upper()
        target["status"] = "PROGRAMADA"

        return True, f"Cita reagendada para el {target['date']} ({target['timeBlock']}).", deepcopy(target)

    @classmethod
    def update_status(cls, app_id: int, new_status: str) -> tuple[bool, str]:
        cls._ensure_demo_data()
        target = next((a for a in cls._appointments if a["id"] == app_id), None)
        if target is None:
            return False, "Cita no encontrada."
        status = new_status.strip().upper()
        if status not in APPOINTMENT_STATUSES:
            return False, "Estado de cita no válido."
        target["status"] = status
        return True, f"Cita marcada como {status}."

    @classmethod
    def delete_appointment(cls, app_id: int) -> tuple[bool, str]:
        cls._ensure_demo_data()
        target = next((a for a in cls._appointments if a["id"] == app_id), None)
        if target is None:
            return False, "Cita no encontrada."
        cls._appointments = [a for a in cls._appointments if a["id"] != app_id]
        return True, f"Cita de {target['patientName']} eliminada."

    # ------------------------------------------------------------------
    # RECORDATORIOS (1 MES, 15 DÍAS Y 1 DÍA ANTES)
    # ------------------------------------------------------------------
    @classmethod
    def get_reminders(cls, reference_date: Optional[date] = None) -> list[dict]:
        """
        Devuelve recordatorios ordenados por urgencia para citas PROGRAMADAS:
        - HOY (0 días)
        - 1 DÍA ANTES (1 día)
        - 15 DÍAS ANTES (2 a 15 días)
        - 1 MES ANTES (16 a 31 días)
        """
        cls._ensure_demo_data()
        today = reference_date or date.today()
        reminders = []

        for a in cls._appointments:
            if a["status"] != "PROGRAMADA":
                continue
            d = parse_date(a["date"])
            if d is None:
                continue
            days_left = (d - today).days
            if days_left < 0 or days_left > 31:
                continue

            if days_left == 0:
                tier = "HOY"
                urgency = "high"
            elif days_left == 1:
                tier = "RECORDATORIO: 1 DÍA ANTES"
                urgency = "high"
            elif days_left <= 15:
                tier = "RECORDATORIO: 15 DÍAS ANTES" if days_left == 15 else f"EN {days_left} DÍAS (VENTANA 15 DÍAS)"
                urgency = "medium"
            else:
                tier = "RECORDATORIO: 1 MES ANTES" if days_left in (30, 31) else f"EN {days_left} DÍAS (VENTANA 1 MES)"
                urgency = "low"

            reminders.append(
                {
                    "appointment": deepcopy(a),
                    "daysLeft": days_left,
                    "tier": tier,
                    "urgency": urgency,
                }
            )

        reminders.sort(key=lambda r: (r["daysLeft"], r["appointment"]["timeBlock"]))
        return reminders
