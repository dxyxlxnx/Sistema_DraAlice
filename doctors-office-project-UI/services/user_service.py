# services/user_service.py
from copy import deepcopy
from datetime import datetime
from typing import Optional


SUPER_USER_ROLE = "SUPER USUARIO"
ADMIN_ROLES = {SUPER_USER_ROLE, "ADMINISTRADORA GENERAL"}
ASSIGNABLE_ROLES = [
    "ADMINISTRADORA GENERAL",
    "MÉDICO INVITADO",
    "ASISTENTE MÉDICO",
    "RECEPCIONISTA",
]
USER_STATUSES = ["ACTIVO", "INACTIVO"]

# Catálogo de permisos del sistema (alineado a PrmUsrSys / RecPrmUsrSys)
PERMISSIONS_CATALOG: list[tuple[str, str]] = [
    ("CONSULTAS_CONTROL", "Consultas Médicas y Control (Valoración / Control)"),
    ("HISTORIAS_CONSULTA", "Historias Clínicas (Consultar y Reportes)"),
    ("HISTORIAS_GESTION", "Historias Clínicas (Cambiar Estado / Eliminar)"),
    ("CITAS_GESTION", "Control de Citas (Agendar y Modificar)"),
    ("VISOR_RX", "Visor de Imágenes Médicas y Convertidor"),
    ("CHATBOT_IA", "Asistente IA de Consulta"),
    ("USUARIOS_ADMIN", "Administración de Usuarios y Permisos"),
]

ALL_PERMISSION_KEYS = [key for key, _ in PERMISSIONS_CATALOG]
PERMISSIONS_LABELS = dict(PERMISSIONS_CATALOG)

DEFAULT_SECURITY_QUESTIONS = [
    ("¿Cuál es el nombre de tu ciudad de nacimiento?", "SAN CRISTOBAL"),
    ("¿Cuál es el nombre de tu primera mascota?", "MAX"),
]


class UserService:
    """
    Servicio demo para la gestión de usuarios, roles, permisos y recuperación de cuenta
    (UsrSys, RolUsrSys, PrmUsrSys, RecPrmUsrSys).
    """

    _users: list[dict] = [
        {
            "id": 1,
            "idCard": "31762757",
            "name": "DYLAN JESÚS CONTRERAS",
            "email": "DESARROLLADOR@SISTEMA.COM",
            "phone": "0414-0000001",
            "role": SUPER_USER_ROLE,
            "specialty": "INGENIERÍA EN SISTEMAS",
            "license": "DEV-SYS-001",
            "status": "ACTIVO",
            "registeredAt": "10/01/2026",
            "password": "123456",
            "permissions": list(ALL_PERMISSION_KEYS),
            "securityQuestions": [
                ("¿Cuál es el nombre de tu ciudad de nacimiento?", "SAN CRISTOBAL"),
                ("¿Cuál es el nombre de tu universidad?", "UNEFA"),
            ],
        },
        {
            "id": 2,
            "idCard": "14582390",
            "name": "DRA. ALICE MENDOZA",
            "email": "DRA.ALICE@CONSULTORIO.COM",
            "phone": "0414-7258910",
            "role": "ADMINISTRADORA GENERAL",
            "specialty": "NEUMONOLOGÍA CLÍNICA",
            "license": "MPPS-48219",
            "status": "ACTIVO",
            "registeredAt": "15/01/2026",
            "password": "123456",
            "permissions": list(ALL_PERMISSION_KEYS),
            "securityQuestions": [
                ("¿Cuál es el nombre de tu ciudad de nacimiento?", "SAN CRISTOBAL"),
                ("¿Cuál es tu especialidad médica principal?", "NEUMONOLOGIA"),
            ],
        },
        {
            "id": 3,
            "idCard": "20415832",
            "name": "LIC. CARMEN RIVAS",
            "email": "CARMEN.RIVAS@CONSULTORIO.COM",
            "phone": "0424-7184420",
            "role": "ASISTENTE MÉDICO",
            "specialty": "ENFERMERÍA RESPIRATORIA",
            "license": "ENF-11204",
            "status": "ACTIVO",
            "registeredAt": "03/02/2026",
            "password": "123456",
            "permissions": ["CONSULTAS_CONTROL", "CITAS_GESTION", "HISTORIAS_CONSULTA"],
            "securityQuestions": list(DEFAULT_SECURITY_QUESTIONS),
        },
        {
            "id": 4,
            "idCard": "16903114",
            "name": "DR. JOSÉ SALAZAR",
            "email": "JOSE.SALAZAR@CONSULTORIO.COM",
            "phone": "0416-6742290",
            "role": "MÉDICO INVITADO",
            "specialty": "NEUMONOLOGÍA",
            "license": "MPPS-51903",
            "status": "INACTIVO",
            "registeredAt": "20/02/2026",
            "password": "123456",
            "permissions": ["HISTORIAS_CONSULTA", "VISOR_RX", "CHATBOT_IA"],
            "securityQuestions": list(DEFAULT_SECURITY_QUESTIONS),
        },
    ]

    @staticmethod
    def validate_id_card(id_card: str) -> tuple[bool, str]:
        """Valida que la cédula sea un número entero de 8 a 9 dígitos, sin letras ni puntos."""
        value = id_card.strip()
        if not value.isdigit() or not (8 <= len(value) <= 9):
            return (
                False,
                "La cédula debe ser un número entero de 8 a 9 dígitos, sin tipo de documento ni puntos.",
            )
        return True, ""

    @staticmethod
    def _sanitize(user: dict) -> dict:
        """Devuelve una copia segura del usuario sin exponer la contraseña."""
        safe = deepcopy(user)
        safe.pop("password", None)
        return safe

    @classmethod
    def _find_raw_by_identifier(cls, identifier: str) -> Optional[dict]:
        key = identifier.strip().upper()
        if not key:
            return None
        for u in cls._users:
            if u["email"].upper() == key or u["idCard"].upper() == key:
                return u
        return None

    @classmethod
    def can_manage_users(cls, current_user: dict) -> bool:
        return (current_user or {}).get("role", "").upper() in ADMIN_ROLES

    @classmethod
    def is_super_user(cls, user: dict) -> bool:
        return (user or {}).get("role", "").upper() == SUPER_USER_ROLE

    @classmethod
    def authenticate(cls, identifier: str, password: str) -> tuple[bool, str, Optional[dict]]:
        identifier = identifier.strip()
        password = password.strip()

        if not identifier or not password:
            return False, "Por favor, ingresa tu cédula (ID) o correo y tu contraseña.", None

        if "@" not in identifier:
            ok_id, err_id = cls.validate_id_card(identifier)
            if not ok_id:
                return False, err_id, None

        user = cls._find_raw_by_identifier(identifier)
        if user is None:
            return (
                False,
                "Usuario no encontrado. Prueba con 14582390 o dra.alice@consultorio.com (clave: 123456).",
                None,
            )

        if user.get("status") != "ACTIVO":
            return False, "Esta cuenta se encuentra INACTIVA. Contacta a la Administradora General.", None

        if user.get("password") != password:
            return False, "Contraseña incorrecta. Verifica tus datos o usa recuperación de contraseña.", None

        return True, "Inicio de sesión exitoso.", cls._sanitize(user)

    @classmethod
    def get_security_questions(cls, identifier: str) -> tuple[bool, str, list[str]]:
        identifier = identifier.strip()
        if not identifier:
            return False, "Ingresa tu cédula (ID) o correo electrónico.", []
        if "@" not in identifier:
            ok_id, err_id = cls.validate_id_card(identifier)
            if not ok_id:
                return False, err_id, []
        user = cls._find_raw_by_identifier(identifier)
        if user is None:
            return False, "No existe una cuenta registrada con ese ID o correo.", []
        questions = [q for q, _ in user.get("securityQuestions", DEFAULT_SECURITY_QUESTIONS)]
        return True, "Cuenta encontrada. Responde tus preguntas de seguridad.", questions

    @classmethod
    def recover_password(
        cls,
        identifier: str,
        answers: list[str],
        new_password: str,
    ) -> tuple[bool, str]:
        user = cls._find_raw_by_identifier(identifier)
        if user is None:
            return False, "Cuenta no encontrada."

        expected = [a.strip().upper() for _, a in user.get("securityQuestions", DEFAULT_SECURITY_QUESTIONS)]
        provided = [a.strip().upper() for a in answers]

        if len(provided) != len(expected) or any(not p for p in provided):
            return False, "Debes responder todas las preguntas de seguridad."

        if provided != expected:
            return False, "Las respuestas de seguridad no coinciden con nuestros registros."

        if len(new_password.strip()) < 6:
            return False, "La nueva contraseña debe tener al menos 6 caracteres."

        user["password"] = new_password.strip()
        return True, "Contraseña restablecida correctamente. Ya puedes iniciar sesión."

    @classmethod
    def change_password(
        cls,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> tuple[bool, str]:
        target = next((u for u in cls._users if u["id"] == user_id), None)
        if target is None:
            return False, "Usuario no encontrado."

        if target.get("password") != current_password.strip():
            return False, "La contraseña actual no es correcta."

        if len(new_password.strip()) < 6:
            return False, "La nueva contraseña debe tener al menos 6 caracteres."

        if new_password.strip() == current_password.strip():
            return False, "La nueva contraseña debe ser diferente a la actual."

        target["password"] = new_password.strip()
        return True, "Contraseña actualizada correctamente."

    @classmethod
    def list_users(cls, query: str = "") -> list[dict]:
        q = query.strip().upper()
        if not q:
            return [cls._sanitize(u) for u in cls._users]
        return [
            cls._sanitize(u)
            for u in cls._users
            if q in u["name"]
            or q in u["idCard"]
            or q in u["email"]
            or q in u["role"]
        ]

    @classmethod
    def get_by_id(cls, user_id: int) -> Optional[dict]:
        for u in cls._users:
            if u["id"] == user_id:
                return cls._sanitize(u)
        return None

    @classmethod
    def update_user(
        cls,
        user_id: int,
        data: dict,
        acting_user: dict,
    ) -> tuple[bool, str, Optional[dict]]:
        if not cls.can_manage_users(acting_user):
            return False, "No tienes permisos para modificar usuarios.", None

        target = next((u for u in cls._users if u["id"] == user_id), None)
        if target is None:
            return False, "Usuario no encontrado.", None

        if cls.is_super_user(target):
            return (
                False,
                "La información del Super Usuario (Desarrollador) está protegida y no puede modificarse.",
                None,
            )

        name = data.get("name", "").strip().upper()
        id_card = data.get("idCard", "").strip().upper()
        email = data.get("email", "").strip().upper()
        role = data.get("role", target["role"]).strip().upper()

        if not name or not id_card or not email:
            return False, "Nombre, cédula y correo son obligatorios.", None

        ok_id, err_id = cls.validate_id_card(id_card)
        if not ok_id:
            return False, err_id, None

        if role == SUPER_USER_ROLE:
            return False, "No se puede asignar el rol de Super Usuario.", None

        target["name"] = name
        target["idCard"] = id_card
        target["email"] = email
        target["phone"] = data.get("phone", "").strip().upper()
        target["specialty"] = data.get("specialty", "").strip().upper()
        target["license"] = data.get("license", "").strip().upper()
        target["role"] = role
        target["status"] = data.get("status", target["status"]).strip().upper()

        if "permissions" in data and isinstance(data["permissions"], list):
            target["permissions"] = [p for p in data["permissions"] if p in PERMISSIONS_LABELS]

        return True, "Información y permisos actualizados correctamente.", cls._sanitize(target)

    @classmethod
    def create_user(
        cls,
        data: dict,
        acting_user: dict,
    ) -> tuple[bool, str, Optional[dict]]:
        if not cls.can_manage_users(acting_user):
            return False, "No tienes permisos para registrar usuarios.", None

        name = data.get("name", "").strip().upper()
        id_card = data.get("idCard", "").strip().upper()
        email = data.get("email", "").strip().upper()
        role = data.get("role", "ASISTENTE MÉDICO").strip().upper()
        password = data.get("password", "123456").strip()

        if not name or not id_card or not email:
            return False, "Nombre, cédula y correo son obligatorios.", None

        ok_id, err_id = cls.validate_id_card(id_card)
        if not ok_id:
            return False, err_id, None

        if len(password) < 6:
            return False, "La contraseña inicial debe tener al menos 6 caracteres.", None

        if role == SUPER_USER_ROLE:
            return False, "No se puede registrar un usuario con rol de Super Usuario.", None

        if any(u["idCard"] == id_card for u in cls._users):
            return False, "Ya existe un usuario registrado con esa cédula.", None

        if any(u["email"] == email for u in cls._users):
            return False, "Ya existe un usuario registrado con ese correo.", None

        permissions = data.get("permissions")
        if not isinstance(permissions, list):
            permissions = ["CONSULTAS_CONTROL", "CITAS_GESTION"]
        else:
            permissions = [p for p in permissions if p in PERMISSIONS_LABELS]

        new_id = max((u["id"] for u in cls._users), default=0) + 1
        new_user = {
            "id": new_id,
            "idCard": id_card,
            "name": name,
            "email": email,
            "phone": data.get("phone", "").strip().upper(),
            "role": role,
            "specialty": data.get("specialty", "").strip().upper(),
            "license": data.get("license", "").strip().upper(),
            "status": "ACTIVO",
            "registeredAt": datetime.now().strftime("%d/%m/%Y"),
            "password": password,
            "permissions": permissions,
            "securityQuestions": list(DEFAULT_SECURITY_QUESTIONS),
        }
        cls._users.append(new_user)
        return True, "Usuario registrado correctamente.", cls._sanitize(new_user)

    @classmethod
    def delete_user(cls, user_id: int, acting_user: dict) -> tuple[bool, str]:
        if not cls.can_manage_users(acting_user):
            return False, "No tienes permisos para eliminar usuarios."

        target = next((u for u in cls._users if u["id"] == user_id), None)
        if target is None:
            return False, "Usuario no encontrado."

        if cls.is_super_user(target):
            return False, "El Super Usuario (Desarrollador) está protegido y no puede eliminarse."

        if target["id"] == (acting_user or {}).get("id"):
            return False, "No puedes eliminar tu propia cuenta mientras tienes la sesión activa."

        cls._users = [u for u in cls._users if u["id"] != user_id]
        return True, f"Usuario {target['name']} eliminado correctamente."

    @classmethod
    def generate_users_report(cls) -> str:
        """Genera un reporte estructurado de los usuarios, roles, estados y permisos."""
        now = datetime.now().strftime("%d/%m/%Y %H:%M")
        total = len(cls._users)
        activos = sum(1 for u in cls._users if u.get("status") == "ACTIVO")
        inactivos = total - activos

        lines = [
            "==================================================================",
            "   REPORTE DE USUARIOS DEL SISTEMA — CONSULTORIO DRA. ALICE",
            "==================================================================",
            f"Fecha de emisión: {now}",
            f"Total de usuarios: {total}  |  Activos: {activos}  |  Inactivos: {inactivos}",
            "------------------------------------------------------------------",
        ]

        for idx, u in enumerate(cls._users, start=1):
            perms = [PERMISSIONS_LABELS.get(p, p) for p in u.get("permissions", [])]
            lines.extend(
                [
                    f"{idx}. {u['name']} ({u['role']})",
                    f"   C.I.: {u['idCard']}  |  Correo: {u['email']}  |  Tel: {u.get('phone', '—')}",
                    f"   Estado: {u.get('status', 'ACTIVO')}  |  Registro: {u.get('registeredAt', '—')}",
                    f"   Permisos ({len(perms)}): {', '.join(perms) if perms else 'NINGUNO'}",
                    "------------------------------------------------------------------",
                ]
            )

        return "\n".join(lines)
