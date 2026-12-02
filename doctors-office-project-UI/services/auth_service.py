# services/auth_service.py
from typing import Optional
from services.user_service import UserService


class AuthService:
    """
    Servicio de autenticación y recuperación de contraseña por preguntas de seguridad.
    """

    @staticmethod
    def login(identifier: str, password: str) -> tuple[bool, str, Optional[dict]]:
        return UserService.authenticate(identifier, password)

    @staticmethod
    def get_security_questions(identifier: str) -> tuple[bool, str, list[str]]:
        return UserService.get_security_questions(identifier)

    @staticmethod
    def recover_password(
        identifier: str,
        answers: list[str],
        new_password: str,
    ) -> tuple[bool, str]:
        return UserService.recover_password(identifier, answers, new_password)
