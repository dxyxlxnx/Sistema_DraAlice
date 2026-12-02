# components/sidebar.py
from typing import Callable
import customtkinter as ctk

from components.icons import get_icon
from config.theme import COLORS, FONTS, RADIUS
from services.user_service import UserService


# Módulos principales del sistema (clave, etiqueta, ícono) alineados a sistem_process.md
NAV_MODULES = [
    ("dashboard", "Inicio", "dashboard"),
    ("consultations", "Consultas y Control", "patients"),
    ("clinical_history", "Historias Clínicas", "clinical_history"),
    ("appointments", "Control de Citas", "appointments"),
    ("xray", "Visor de Rx", "xray"),
    ("chatbot", "Asistente IA", "chatbot"),
    ("users", "Usuarios", "users"),
]


class Sidebar(ctk.CTkFrame):
    """
    Barra lateral desplegable para navegación entre módulos del sistema:
    - Cabecera: nombre del usuario autenticado (visible al desplegar) + botón desplegar/contraer.
    - Zona media (mayor espacio): ícono + nombre de cada módulo del sistema.
    - Zona inferior (bloque continuo): Configuración y Cerrar sesión con disposición ícono + texto.
    """

    EXPANDED_WIDTH = 248
    COLLAPSED_WIDTH = 72
    HOVER_BG = "#3350a3"
    LOGOUT_HOVER_BG = "#b91c1c"
    DIVIDER_COLOR = "#3b56a6"

    def __init__(
        self,
        master,
        user: dict,
        on_navigate: Callable[[str], None],
        on_logout: Callable[[], None],
        initial_module: str = "dashboard",
        start_expanded: bool = True,
    ):
        self._expanded = start_expanded
        initial_width = self.EXPANDED_WIDTH if start_expanded else self.COLLAPSED_WIDTH

        super().__init__(
            master,
            width=initial_width,
            fg_color=COLORS["primary_dark"],
            corner_radius=0,
        )
        self.pack_propagate(False)

        self.user = user or {}
        self.on_navigate = on_navigate
        self.on_logout = on_logout
        self.active_module = initial_module

        # Registro de botones para actualizar estado activo y texto al desplegar/contraer
        self._nav_buttons: dict[str, tuple[ctk.CTkButton, str]] = {}

        self._build_header()
        self._build_divider()
        self._build_middle_nav()
        self._build_divider()
        self._build_bottom_block()

        self._apply_layout_state()
        self.set_active(initial_module)

    # ------------------------------------------------------------------
    # 1. CABECERA: NOMBRE DEL USUARIO (CLICABLE -> PERFIL) + BOTÓN DESPLEGAR
    # ------------------------------------------------------------------
    def _build_header(self):
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent", height=72)
        self.header_frame.pack(fill="x", padx=12, pady=(16, 12))
        self.header_frame.pack_propagate(False)

        user_name = self.user.get("name") or self.user.get("email", "USUARIO")
        user_role = self.user.get("role", "")

        # Bloque clicable con el nombre y rol del usuario (visible al desplegar)
        self.user_info_frame = ctk.CTkFrame(
            self.header_frame,
            fg_color="transparent",
            corner_radius=RADIUS["md"],
            cursor="hand2",
        )

        self.user_name_label = ctk.CTkLabel(
            self.user_info_frame,
            text=user_name,
            font=(FONTS["label"][0], 13, "bold"),
            text_color=COLORS["white"],
            anchor="w",
            cursor="hand2",
        )
        self.user_name_label.pack(fill="x", padx=8, pady=(6, 0))

        self.user_role_label = ctk.CTkLabel(
            self.user_info_frame,
            text=user_role or "Ver perfil",
            font=FONTS["tiny_bold"],
            text_color=COLORS["primary_light"],
            anchor="w",
            cursor="hand2",
        )
        self.user_role_label.pack(fill="x", padx=8, pady=(1, 6))

        for widget in (self.user_info_frame, self.user_name_label, self.user_role_label):
            widget.bind("<Button-1>", lambda _e: self._handle_select("profile"))
            widget.bind("<Enter>", self._on_user_hover_enter)
            widget.bind("<Leave>", self._on_user_hover_leave)

        self.toggle_btn = ctk.CTkButton(
            self.header_frame,
            text="",
            width=40,
            height=40,
            corner_radius=RADIUS["md"],
            fg_color="transparent",
            hover_color=self.HOVER_BG,
            command=self.toggle,
        )

    def _on_user_hover_enter(self, _event=None):
        if self.active_module != "profile":
            self.user_info_frame.configure(fg_color=self.HOVER_BG)

    def _on_user_hover_leave(self, _event=None):
        if self.active_module != "profile":
            self.user_info_frame.configure(fg_color="transparent")

    def update_user(self, user: dict):
        """Actualiza el nombre y rol mostrados en la cabecera si se edita el perfil."""
        self.user = user or {}
        user_name = self.user.get("name") or self.user.get("email", "USUARIO")
        user_role = self.user.get("role", "")
        self.user_name_label.configure(text=user_name)
        self.user_role_label.configure(text=user_role or "Ver perfil")

    def _build_divider(self):
        ctk.CTkFrame(
            self,
            height=1,
            fg_color=self.DIVIDER_COLOR,
            corner_radius=0,
        ).pack(fill="x", padx=14, pady=4)

    # ------------------------------------------------------------------
    # 2. ZONA MEDIA: MÓDULOS PRINCIPALES (MAYOR PARTE DEL ESPACIO)
    # ------------------------------------------------------------------
    def _build_middle_nav(self):
        self.middle_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.middle_frame.pack(fill="both", expand=True, padx=10, pady=10)

        can_manage_users = UserService.can_manage_users(self.user)
        for key, label, icon_name in NAV_MODULES:
            if key == "users" and not can_manage_users:
                continue
            btn = self._create_nav_button(
                parent=self.middle_frame,
                label=label,
                icon_name=icon_name,
                command=lambda k=key: self._handle_select(k),
            )
            btn.pack(fill="x", pady=3)
            self._nav_buttons[key] = (btn, label)

    # ------------------------------------------------------------------
    # 3. ZONA INFERIOR: BLOQUE CONTINUO (CONFIGURACIÓN + CERRAR SESIÓN)
    # ------------------------------------------------------------------
    def _build_bottom_block(self):
        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_frame.pack(fill="x", side="bottom", padx=10, pady=(8, 16))

        self.settings_btn = self._create_nav_button(
            parent=self.bottom_frame,
            label="Configuración",
            icon_name="settings",
            command=lambda: self._handle_select("settings"),
        )
        self.settings_btn.pack(fill="x", pady=(0, 2))
        self._nav_buttons["settings"] = (self.settings_btn, "Configuración")

        self.logout_btn = self._create_nav_button(
            parent=self.bottom_frame,
            label="Cerrar sesión",
            icon_name="logout",
            command=self.on_logout,
            hover_color=self.LOGOUT_HOVER_BG,
        )
        self.logout_btn.pack(fill="x", pady=(2, 0))

    # ------------------------------------------------------------------
    # CONSTRUCTOR DE BOTÓN ESTÁNDAR (ÍCONO + PALABRA)
    # ------------------------------------------------------------------
    def _create_nav_button(
        self,
        parent,
        label: str,
        icon_name: str,
        command: Callable[[], None],
        hover_color: str | None = None,
    ) -> ctk.CTkButton:
        icon = get_icon(icon_name, color=COLORS["white"], size=20)
        return ctk.CTkButton(
            parent,
            text=f"  {label}",
            image=icon,
            compound="left",
            anchor="w",
            height=42,
            corner_radius=RADIUS["md"],
            fg_color="transparent",
            hover_color=hover_color or self.HOVER_BG,
            text_color=COLORS["white"],
            font=FONTS["button"],
            command=command,
        )

    # ------------------------------------------------------------------
    # ESTADO DESPLEGADO / CONTRAÍDO Y MÓDULO ACTIVO
    # ------------------------------------------------------------------
    def toggle(self):
        self._expanded = not self._expanded
        self._apply_layout_state()

    def _apply_layout_state(self):
        if self._expanded:
            self.configure(width=self.EXPANDED_WIDTH)
            self.toggle_btn.pack_forget()
            self.user_info_frame.pack(side="left", fill="both", expand=True, padx=(6, 4), pady=8)
            self.toggle_btn.configure(image=get_icon("collapse", color=COLORS["white"], size=18))
            self.toggle_btn.pack(side="right", pady=8)

            for btn, label in self._nav_buttons.values():
                btn.configure(text=f"  {label}", anchor="w")
            self.logout_btn.configure(text="  Cerrar sesión", anchor="w")
        else:
            self.configure(width=self.COLLAPSED_WIDTH)
            self.user_info_frame.pack_forget()
            self.toggle_btn.pack_forget()
            self.toggle_btn.configure(image=get_icon("menu", color=COLORS["white"], size=20))
            self.toggle_btn.pack(expand=True)

            for btn, _label in self._nav_buttons.values():
                btn.configure(text="", anchor="center")
            self.logout_btn.configure(text="", anchor="center")

    def _handle_select(self, module_key: str):
        self.set_active(module_key)
        self.on_navigate(module_key)

    def set_active(self, module_key: str):
        self.active_module = module_key
        for key, (btn, _label) in self._nav_buttons.items():
            if key == module_key:
                btn.configure(fg_color=COLORS["primary"], hover_color=COLORS["primary"])
            else:
                btn.configure(fg_color="transparent", hover_color=self.HOVER_BG)

        # Resaltar cabecera de usuario si está viendo su perfil
        if module_key == "profile":
            self.user_info_frame.configure(fg_color=COLORS["primary"])
        else:
            self.user_info_frame.configure(fg_color="transparent")
