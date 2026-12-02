# layouts/main_layout.py
from typing import Callable
import customtkinter as ctk

from components import Sidebar
from config.theme import COLORS, FONTS, RADIUS
from views.appointments_view import AppointmentsView
from views.clinical_history_view import ClinicalHistoryView
from views.consultations_view import ConsultationsView
from views.dashboard_view import DashboardView
from views.profile_view import ProfileView
from views.users_view import UsersView
from views.xray_viewer_view import XRayViewerView


MODULE_TITLES = {
    "profile": ("Control Personal de Cuenta", "Información personal, permisos y cambio de contraseña."),
    "dashboard": ("Inicio", "Resumen general de la jornada del consultorio."),
    "consultations": ("Consultas Médicas y Control", "Primera valoración y control evolutivo de pacientes."),
    "clinical_history": ("Control de Historias Clínicas", "Consulta de expedientes, reportes y gestión de estado."),
    "appointments": ("Control de Citas", "Calendario dinámico, bloques de tiempo y recordatorios."),
    "xray": ("Visor de Imágenes Médicas", "Visualización de placas Rx de tórax y convertidor de formatos."),
    "chatbot": ("Asistente IA", "Chatbot de consulta de síntomas y patologías."),
    "users": ("Usuarios", "Registro y gestión de cuentas, roles y permisos."),
    "settings": ("Configuración", "Preferencias del sistema, respaldos y sincronización."),
}


class MainLayout(ctk.CTkFrame):
    """
    Contenedor principal de la aplicación autenticada:
    - Izquierda: Sidebar desplegable.
    - Derecha: Área dinámica donde se monta la vista del módulo seleccionado.
    """

    def __init__(self, master, user: dict, on_logout: Callable[[], None]):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        self.user = user
        self.on_logout = on_logout
        self.current_module_view = None

        self.sidebar = Sidebar(
            master=self,
            user=self.user,
            on_navigate=self.navigate_to,
            on_logout=self.on_logout,
            initial_module="dashboard",
            start_expanded=True,
        )
        self.sidebar.pack(side="left", fill="y")

        self.content_area = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_body"],
            corner_radius=0,
        )
        self.content_area.pack(side="right", fill="both", expand=True)

        self.navigate_to("dashboard")

    def navigate_to(self, module_key: str):
        """Reemplaza la vista actual dentro del área de contenido y sincroniza la sidebar."""
        self.sidebar.set_active(module_key)

        if self.current_module_view is not None:
            self.current_module_view.destroy()

        if module_key == "dashboard":
            view = DashboardView(
                master=self.content_area,
                user=self.user,
                on_navigate=self.navigate_to,
            )
        elif module_key == "profile":
            view = ProfileView(
                master=self.content_area,
                user=self.user,
            )
        elif module_key == "consultations":
            view = ConsultationsView(master=self.content_area)
        elif module_key == "clinical_history":
            view = ClinicalHistoryView(
                master=self.content_area,
                current_user=self.user,
            )
        elif module_key == "appointments":
            view = AppointmentsView(master=self.content_area)
        elif module_key == "xray":
            view = XRayViewerView(master=self.content_area)
        elif module_key == "users":
            view = UsersView(
                master=self.content_area,
                current_user=self.user,
                on_current_user_updated=self.sidebar.update_user,
            )
        else:
            # Aquí se irán conectando las vistas reales a medida que se desarrollen
            view = self._build_placeholder_view(module_key)

        self.current_module_view = view
        self.current_module_view.pack(fill="both", expand=True)

    def _build_placeholder_view(self, module_key: str) -> ctk.CTkFrame:
        title, subtitle = MODULE_TITLES.get(
            module_key, (module_key.title(), "Módulo en desarrollo.")
        )

        container = ctk.CTkFrame(self.content_area, fg_color="transparent")

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(28, 20))

        ctk.CTkLabel(
            header,
            text=title,
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            header,
            text=subtitle,
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        card = ctk.CTkFrame(
            container,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="both", expand=True, padx=32, pady=(0, 32))

        ctk.CTkLabel(
            card,
            text=f"Módulo de {title}\nListo para implementar",
            font=FONTS["section_title"],
            text_color=COLORS["text_secondary"],
            justify="center",
        ).place(relx=0.5, rely=0.5, anchor="center")

        return container
