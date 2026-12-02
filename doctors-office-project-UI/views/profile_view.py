# views/profile_view.py
import customtkinter as ctk

from components import InputField, PasswordField, PrimaryButton
from config.theme import COLORS, FONTS, RADIUS
from services.user_service import PERMISSIONS_LABELS, UserService


class ProfileView(ctk.CTkScrollableFrame):
    """
    Control personal e información de cuenta propia (disponible para todos los usuarios):
    - Información personal de registro (solo lectura).
    - Rol y permisos asignados a la cuenta.
    - Cambio de contraseña propia.
    """

    def __init__(self, master, user: dict):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        self.user = user or {}

        self._build_header()
        self._build_summary_card()
        self._build_details_card()
        self._build_permissions_card()
        self._build_password_card()

    # ------------------------------------------------------------------
    # ENCABEZADO DE LA VISTA
    # ------------------------------------------------------------------
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(28, 18))

        ctk.CTkLabel(
            header,
            text="Control Personal e Información de Cuenta",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            header,
            text="Consulta tus datos de registro, rol, permisos asignados y actualiza tu contraseña.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

    # ------------------------------------------------------------------
    # TARJETA DE RESUMEN (AVATAR + NOMBRE + ROL + ESTADO)
    # ------------------------------------------------------------------
    def _build_summary_card(self):
        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", padx=32, pady=(0, 20))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=24, pady=20)

        name = self.user.get("name", "USUARIO")
        initials = self._extract_initials(name)

        avatar_frame = ctk.CTkFrame(
            inner,
            width=64,
            height=64,
            corner_radius=32,
            fg_color=COLORS["primary"],
        )
        avatar_frame.pack(side="left", padx=(0, 18))
        avatar_frame.pack_propagate(False)

        ctk.CTkLabel(
            avatar_frame,
            text=initials,
            font=(FONTS["title"][0], 20, "bold"),
            text_color=COLORS["white"],
        ).place(relx=0.5, rely=0.5, anchor="center")

        info = ctk.CTkFrame(inner, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(
            info,
            text=name,
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        role = self.user.get("role", "USUARIO")
        specialty = self.user.get("specialty", "")
        sub_text = f"{role}  •  {specialty}" if specialty else role
        ctk.CTkLabel(
            info,
            text=sub_text,
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        status = self.user.get("status", "ACTIVO")
        badge = ctk.CTkFrame(
            inner,
            fg_color="#dcfce7",
            corner_radius=RADIUS["md"],
        )
        badge.pack(side="right", padx=(12, 0))

        ctk.CTkLabel(
            badge,
            text=f"● {status}",
            font=FONTS["tiny_bold"],
            text_color=COLORS["success"],
        ).pack(padx=12, pady=6)

    # ------------------------------------------------------------------
    # TARJETA DE DATOS DE REGISTRO (SOLO LECTURA, 2 COLUMNAS)
    # ------------------------------------------------------------------
    def _build_details_card(self):
        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", padx=32, pady=(0, 20))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=24, pady=24)

        ctk.CTkLabel(
            inner,
            text="Datos de la Cuenta",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x", pady=(0, 16))

        grid = ctk.CTkFrame(inner, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="col")
        grid.grid_columnconfigure(1, weight=1, uniform="col")

        fields = [
            ("Nombre completo", self.user.get("name", "NO REGISTRADO")),
            ("Cédula de identidad", self.user.get("idCard", "NO REGISTRADA")),
            ("Correo electrónico", self.user.get("email", "NO REGISTRADO")),
            ("Teléfono de contacto", self.user.get("phone", "NO REGISTRADO")),
            ("Especialidad", self.user.get("specialty", "NO ASIGNADA")),
            ("Registro sanitario / MPPS", self.user.get("license", "NO ASIGNADO")),
            ("Rol en el sistema", self.user.get("role", "USUARIO")),
            ("Fecha de registro", self.user.get("registeredAt", "—")),
        ]

        for idx, (label, value) in enumerate(fields):
            row, col = divmod(idx, 2)
            pad_x = (0, 12) if col == 0 else (12, 0)
            field = self._create_readonly_field(grid, label, value)
            field.grid(row=row, column=col, sticky="ew", padx=pad_x, pady=(0, 14))

        ctk.CTkLabel(
            inner,
            text="Para modificar estos datos personales, acude al módulo de Administración de Usuarios (acceso exclusivo para Administradora General y Super Usuario).",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            wraplength=760,
            justify="left",
        ).pack(fill="x", pady=(4, 0))

    # ------------------------------------------------------------------
    # TARJETA DE PERMISOS ASIGNADOS
    # ------------------------------------------------------------------
    def _build_permissions_card(self):
        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", padx=32, pady=(0, 20))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=24, pady=22)

        ctk.CTkLabel(
            inner,
            text="Permisos Asignados a tu Cuenta",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x", pady=(0, 12))

        perms = self.user.get("permissions", [])
        if not perms:
            ctk.CTkLabel(
                inner,
                text="Tu cuenta no tiene permisos adicionales asignados.",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).pack(fill="x")
            return

        grid = ctk.CTkFrame(inner, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="perm_col")
        grid.grid_columnconfigure(1, weight=1, uniform="perm_col")

        for idx, perm_key in enumerate(perms):
            row, col = divmod(idx, 2)
            pad_x = (0, 8) if col == 0 else (8, 0)
            pill = ctk.CTkFrame(
                grid,
                fg_color="#eff6ff",
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color="#bfdbfe",
            )
            pill.grid(row=row, column=col, sticky="ew", padx=pad_x, pady=4)

            ctk.CTkLabel(
                pill,
                text=f"✓  {PERMISSIONS_LABELS.get(perm_key, perm_key)}",
                font=FONTS["small_bold"],
                text_color=COLORS["primary_dark"],
                anchor="w",
            ).pack(fill="x", padx=12, pady=8)

    # ------------------------------------------------------------------
    # TARJETA DE CAMBIO DE CONTRASEÑA PROPIA
    # ------------------------------------------------------------------
    def _build_password_card(self):
        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", padx=32, pady=(0, 32))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=24, pady=24)

        ctk.CTkLabel(
            inner,
            text="Seguridad y Cambio de Contraseña",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        ctk.CTkLabel(
            inner,
            text="Puedes actualizar tu contraseña personal en cualquier momento.",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(0, 16))

        grid = ctk.CTkFrame(inner, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="pw_col")
        grid.grid_columnconfigure(1, weight=1, uniform="pw_col")
        grid.grid_columnconfigure(2, weight=1, uniform="pw_col")

        self.cur_pw = PasswordField(grid, label="Contraseña actual")
        self.cur_pw.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        self.new_pw = PasswordField(grid, label="Nueva contraseña", placeholder="Mínimo 6 caracteres")
        self.new_pw.grid(row=0, column=1, sticky="ew", padx=5)

        self.cfm_pw = PasswordField(grid, label="Confirmar contraseña", placeholder="Repite la nueva clave")
        self.cfm_pw.grid(row=0, column=2, sticky="ew", padx=(10, 0))

        footer = ctk.CTkFrame(inner, fg_color="transparent")
        footer.pack(fill="x", pady=(16, 0))

        self.pw_feedback = ctk.CTkLabel(
            footer,
            text="",
            font=FONTS["small"],
            text_color=COLORS["success"],
            anchor="w",
        )
        self.pw_feedback.pack(side="left", fill="x", expand=True)

        PrimaryButton(
            footer,
            text="Actualizar contraseña",
            width=190,
            height=40,
            command=self._handle_change_password,
        ).pack(side="right")

    def _handle_change_password(self):
        cur = self.cur_pw.get()
        new = self.new_pw.get()
        cfm = self.cfm_pw.get()

        if not cur or not new or not cfm:
            self.pw_feedback.configure(
                text="Completa todos los campos de contraseña.",
                text_color=COLORS["error"],
            )
            return

        if new != cfm:
            self.pw_feedback.configure(
                text="La confirmación no coincide con la nueva contraseña.",
                text_color=COLORS["error"],
            )
            return

        ok, message = UserService.change_password(
            user_id=self.user.get("id", -1),
            current_password=cur,
            new_password=new,
        )
        self.pw_feedback.configure(
            text=message,
            text_color=COLORS["success"] if ok else COLORS["error"],
        )
        if ok:
            self.cur_pw.clear()
            self.new_pw.clear()
            self.cfm_pw.clear()

    def _create_readonly_field(self, parent, label: str, value: str) -> ctk.CTkFrame:
        field = InputField(parent, label=label)
        field.set(value)
        field.entry.configure(
            state="readonly",
            fg_color=COLORS["bg_body"],
            text_color=COLORS["text_main"],
        )
        return field

    @staticmethod
    def _extract_initials(name: str) -> str:
        prefixes = {"DR", "DRA", "LIC", "ING", "SR", "SRA"}
        parts = [p for p in name.replace(".", "").split() if p]
        filtered = [p for p in parts if p.upper() not in prefixes] or parts
        if not filtered:
            return "U"
        if len(filtered) == 1:
            return filtered[0][:2].upper()
        return (filtered[0][0] + filtered[-1][0]).upper()
