# views/users_view.py
from tkinter import filedialog
from typing import Callable, Optional
import customtkinter as ctk

from components import InputField, PasswordField, PrimaryButton, SelectField
from config.theme import COLORS, FONTS, RADIUS
from services.pdf_export_service import PdfExportService
from services.user_service import (
    ASSIGNABLE_ROLES,
    PERMISSIONS_CATALOG,
    PERMISSIONS_LABELS,
    USER_STATUSES,
    UserService,
)


class UsersView(ctk.CTkFrame):
    """
    Módulo de Administración de Usuarios (exclusivo para Máster y Administradora General):
    - Listado de usuarios con buscador, rol, estado y conteo de permisos.
    - Ficha desplegable al hacer clic con opción de modificar información y permisos
      (el Super Usuario / Desarrollador está estrictamente protegido).
    - Eliminación de usuarios con confirmación inline (protegiendo al Super Usuario y a la cuenta activa).
    - Registro de nuevos usuarios con asignación de permisos.
    - Generación y exportación de reportes de usuarios.
    """

    def __init__(
        self,
        master,
        current_user: dict,
        on_current_user_updated: Optional[Callable[[dict], None]] = None,
    ):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        self.current_user = current_user or {}
        self.on_current_user_updated = on_current_user_updated
        self.can_manage = UserService.can_manage_users(self.current_user)

        self.selected_user_id: Optional[int] = None
        self.mode: str = "empty"  # "empty" | "view" | "edit" | "create" | "report"
        self.confirming_delete: bool = False
        self._perm_vars: dict[str, ctk.BooleanVar] = {}

        self._build_header()
        if not self.can_manage:
            self._build_restricted_notice()
            return

        self._build_body()
        self._refresh_user_list()

    # ------------------------------------------------------------------
    # ENCABEZADO DEL MÓDULO
    # ------------------------------------------------------------------
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(28, 16))

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_box,
            text="Administración de Usuarios y Permisos",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            title_box,
            text="Gestiona cuentas, roles, permisos por módulo y genera reportes de usuarios.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        if self.can_manage:
            PrimaryButton(
                header,
                text="+ Nuevo usuario",
                width=155,
                height=40,
                command=self._start_create_user,
            ).pack(side="right", padx=(10, 0))

            ctk.CTkButton(
                header,
                text="Reporte de usuarios",
                width=165,
                height=40,
                corner_radius=RADIUS["md"],
                fg_color=COLORS["white"],
                hover_color=COLORS["border"],
                text_color=COLORS["primary_dark"],
                border_width=1,
                border_color=COLORS["border"],
                font=FONTS["button"],
                command=self._show_report,
            ).pack(side="right")

    def _build_restricted_notice(self):
        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="both", expand=True, padx=32, pady=(0, 32))
        ctk.CTkLabel(
            card,
            text="Acceso restringido\nSolo el Super Usuario (Máster) y la Administradora General\npueden administrar usuarios y permisos.",
            font=FONTS["section_title"],
            text_color=COLORS["text_secondary"],
            justify="center",
        ).place(relx=0.5, rely=0.5, anchor="center")

    # ------------------------------------------------------------------
    # CUERPO DIVIDIDO: LISTADO (IZQUIERDA) + DETALLE (DERECHA)
    # ------------------------------------------------------------------
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=32, pady=(0, 28))
        body.grid_columnconfigure(0, weight=42, uniform="users_split")
        body.grid_columnconfigure(1, weight=58, uniform="users_split")
        body.grid_rowconfigure(0, weight=1)

        left_card = ctk.CTkFrame(
            body,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        search_frame = ctk.CTkFrame(left_card, fg_color="transparent")
        search_frame.pack(fill="x", padx=16, pady=(16, 10))

        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="Buscar por nombre, cédula o rol...",
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_main"],
            placeholder_text_color=COLORS["text_secondary"],
            font=FONTS["input"],
        )
        self.search_entry.pack(fill="x")
        self.search_entry.bind("<KeyRelease>", lambda _e: self._refresh_user_list())

        self.count_label = ctk.CTkLabel(
            left_card,
            text="",
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        )
        self.count_label.pack(fill="x", padx=18, pady=(0, 6))

        self.list_scroll = ctk.CTkScrollableFrame(
            left_card,
            fg_color="transparent",
            corner_radius=0,
        )
        self.list_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 12))

        self.detail_card = ctk.CTkFrame(
            body,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.detail_card.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        self._render_empty_detail()

    # ------------------------------------------------------------------
    # LISTADO DE USUARIOS
    # ------------------------------------------------------------------
    def _refresh_user_list(self):
        for child in self.list_scroll.winfo_children():
            child.destroy()

        query = self.search_entry.get()
        users = UserService.list_users(query)
        self.count_label.configure(text=f"{len(users)} usuario(s) encontrado(s)")

        if not users:
            ctk.CTkLabel(
                self.list_scroll,
                text="No se encontraron usuarios con ese criterio.",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
            ).pack(pady=32)
            return

        for user in users:
            self._build_user_row(user)

    def _build_user_row(self, user: dict):
        uid = user["id"]
        is_selected = uid == self.selected_user_id and self.mode in ("view", "edit")
        is_super = UserService.is_super_user(user)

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
        inner.pack(fill="x", padx=14, pady=12)

        top_line = ctk.CTkFrame(inner, fg_color="transparent", cursor="hand2")
        top_line.pack(fill="x")

        name_lbl = ctk.CTkLabel(
            top_line,
            text=user["name"],
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            anchor="w",
            cursor="hand2",
        )
        name_lbl.pack(side="left", fill="x", expand=True)

        status_active = user.get("status") == "ACTIVO"
        status_lbl = ctk.CTkLabel(
            top_line,
            text=f"● {user.get('status', 'ACTIVO')}",
            font=FONTS["tiny_bold"],
            text_color=COLORS["success"] if status_active else COLORS["text_secondary"],
            cursor="hand2",
        )
        status_lbl.pack(side="right", padx=(8, 0))

        role_bg = "#fef3c7" if is_super else "#dbeafe"
        role_fg = "#92400e" if is_super else COLORS["primary_dark"]
        role_badge = ctk.CTkFrame(inner, fg_color=role_bg, corner_radius=6, cursor="hand2")
        role_badge.pack(anchor="w", pady=(6, 4))

        role_text = f"{user['role']} (PROTEGIDO)" if is_super else user["role"]
        role_lbl = ctk.CTkLabel(
            role_badge,
            text=role_text,
            font=FONTS["tiny_bold"],
            text_color=role_fg,
            cursor="hand2",
        )
        role_lbl.pack(padx=8, pady=2)

        perms_count = len(user.get("permissions", []))
        meta_lbl = ctk.CTkLabel(
            inner,
            text=f"C.I: {user['idCard']}  •  {perms_count} permiso(s)",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            cursor="hand2",
        )
        meta_lbl.pack(fill="x")

        for w in (row, inner, top_line, name_lbl, status_lbl, role_badge, role_lbl, meta_lbl):
            w.bind("<Button-1>", lambda _e, target_id=uid: self._select_user(target_id))

    # ------------------------------------------------------------------
    # PANEL DERECHO: VISTA / EDICIÓN DE USUARIO
    # ------------------------------------------------------------------
    def _clear_detail_panel(self):
        for child in self.detail_card.winfo_children():
            child.destroy()

    def _render_empty_detail(self, feedback_msg: str = ""):
        self.mode = "empty"
        self.confirming_delete = False
        self._clear_detail_panel()
        box = ctk.CTkFrame(self.detail_card, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            box,
            text="Información del Usuario",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
        ).pack(pady=(0, 6))

        ctk.CTkLabel(
            box,
            text="Haz clic sobre un usuario del listado para\ndesplegar su información personal y permisos.",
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

    def _select_user(self, user_id: int, editing: bool = False):
        self.selected_user_id = user_id
        self.mode = "edit" if editing else "view"
        self.confirming_delete = False
        self._refresh_user_list()
        self._render_user_detail()

    def _render_user_detail(self, feedback_msg: str = "", feedback_error: bool = False):
        self._clear_detail_panel()
        user = UserService.get_by_id(self.selected_user_id)
        if user is None:
            self._render_empty_detail()
            return

        is_super = UserService.is_super_user(user)
        is_self = user["id"] == self.current_user.get("id")
        can_edit_this = self.can_manage and not is_super
        can_delete_this = self.can_manage and not is_super and not is_self
        editing = self.mode == "edit" and can_edit_this

        scroll = ctk.CTkScrollableFrame(self.detail_card, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        # Cabecera de la ficha
        top_bar = ctk.CTkFrame(scroll, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 14))

        info_col = ctk.CTkFrame(top_bar, fg_color="transparent")
        info_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            info_col,
            text=user["name"],
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            info_col,
            text=f"{user['role']}  •  Registrado el {user.get('registeredAt', '—')}",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        if can_edit_this and not editing:
            if can_delete_this:
                ctk.CTkButton(
                    top_bar,
                    text="Eliminar",
                    width=92,
                    height=36,
                    corner_radius=RADIUS["md"],
                    fg_color="#fee2e2",
                    hover_color="#fecaca",
                    text_color=COLORS["error"],
                    font=FONTS["small_bold"],
                    command=self._ask_delete_confirmation,
                ).pack(side="right", padx=(8, 0))

            PrimaryButton(
                top_bar,
                text="Modificar",
                width=115,
                height=36,
                command=lambda: self._select_user(user["id"], editing=True),
            ).pack(side="right", padx=(8, 0))

        # Barra de confirmación inline para eliminar usuario
        if self.confirming_delete and can_delete_this:
            del_banner = ctk.CTkFrame(
                scroll,
                fg_color="#fef2f2",
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color="#fca5a5",
            )
            del_banner.pack(fill="x", pady=(0, 14))

            ctk.CTkLabel(
                del_banner,
                text=f"¿Confirmas eliminar permanentemente a {user['name']}?",
                font=FONTS["small_bold"],
                text_color=COLORS["error"],
                anchor="w",
            ).pack(side="left", fill="x", expand=True, padx=12, pady=10)

            ctk.CTkButton(
                del_banner,
                text="Cancelar",
                width=80,
                height=30,
                corner_radius=RADIUS["sm"],
                fg_color=COLORS["white"],
                hover_color=COLORS["border"],
                text_color=COLORS["text_main"],
                font=FONTS["tiny_bold"],
                command=self._cancel_delete_confirmation,
            ).pack(side="right", padx=(6, 10), pady=8)

            ctk.CTkButton(
                del_banner,
                text="Sí, eliminar",
                width=96,
                height=30,
                corner_radius=RADIUS["sm"],
                fg_color=COLORS["error"],
                hover_color="#b91c1c",
                text_color=COLORS["white"],
                font=FONTS["tiny_bold"],
                command=lambda: self._handle_delete_user(user["id"]),
            ).pack(side="right", pady=8)

        # Aviso de protección para el Super Usuario (Desarrollador)
        if is_super:
            banner = ctk.CTkFrame(
                scroll,
                fg_color="#fef3c7",
                corner_radius=RADIUS["md"],
                border_width=1,
                border_color="#f59e0b",
            )
            banner.pack(fill="x", pady=(0, 14))
            ctk.CTkLabel(
                banner,
                text="Cuenta protegida: la información y permisos del Super Usuario (Desarrollador) no pueden ser modificados ni eliminados.",
                font=FONTS["small_bold"],
                text_color="#92400e",
                anchor="w",
                wraplength=480,
                justify="left",
            ).pack(fill="x", padx=14, pady=10)

        # Datos personales (2 columnas)
        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="detail_col")
        grid.grid_columnconfigure(1, weight=1, uniform="detail_col")

        self.f_name = self._build_detail_field(grid, "Nombre completo", user["name"], editing)
        self.f_name.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.f_id_card = self._build_detail_field(grid, "Cédula de identidad", user["idCard"], editing)
        self.f_id_card.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        self.f_email = self._build_detail_field(grid, "Correo electrónico", user["email"], editing)
        self.f_email.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.f_phone = self._build_detail_field(grid, "Teléfono", user.get("phone", ""), editing)
        self.f_phone.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        self.f_specialty = self._build_detail_field(grid, "Especialidad / Área", user.get("specialty", ""), editing)
        self.f_specialty.grid(row=2, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.f_license = self._build_detail_field(grid, "Registro sanitario / Código", user.get("license", ""), editing)
        self.f_license.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        if editing:
            self.f_role = self._build_option_field(
                grid, "Rol del usuario", ASSIGNABLE_ROLES, user["role"]
            )
            self.f_role.grid(row=3, column=0, sticky="ew", padx=(0, 10), pady=(0, 14))

            self.f_status = self._build_option_field(
                grid, "Estado de la cuenta", USER_STATUSES, user.get("status", "ACTIVO")
            )
            self.f_status.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=(0, 14))
        else:
            f_role_ro = self._build_detail_field(grid, "Rol del usuario", user["role"], False)
            f_role_ro.grid(row=3, column=0, sticky="ew", padx=(0, 10), pady=(0, 14))

            f_status_ro = self._build_detail_field(grid, "Estado de la cuenta", user.get("status", "ACTIVO"), False)
            f_status_ro.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=(0, 14))

        # Sección de permisos asignados
        self._build_permissions_section(scroll, user.get("permissions", []), editable=editing)

        # Mensaje de feedback
        self.detail_feedback = ctk.CTkLabel(
            scroll,
            text=feedback_msg,
            font=FONTS["small"],
            text_color=COLORS["error"] if feedback_error else COLORS["success"],
            anchor="w",
        )
        self.detail_feedback.pack(fill="x", pady=(8, 6))

        if editing:
            actions = ctk.CTkFrame(scroll, fg_color="transparent")
            actions.pack(fill="x", pady=(4, 0))

            ctk.CTkButton(
                actions,
                text="Cancelar",
                height=40,
                width=120,
                corner_radius=RADIUS["md"],
                fg_color=COLORS["bg_body"],
                hover_color=COLORS["border"],
                text_color=COLORS["text_main"],
                border_width=1,
                border_color=COLORS["border"],
                font=FONTS["button"],
                command=lambda: self._select_user(user["id"], editing=False),
            ).pack(side="right", padx=(10, 0))

            PrimaryButton(
                actions,
                text="Guardar cambios",
                width=165,
                height=40,
                command=lambda: self._handle_save_user(user["id"]),
            ).pack(side="right")

    def _build_permissions_section(self, parent, current_perms: list[str], editable: bool):
        box = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_body"],
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color=COLORS["border"],
        )
        box.pack(fill="x", pady=(4, 4))

        ctk.CTkLabel(
            box,
            text="Permisos de Acceso por Módulo",
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 8))

        self._perm_vars = {}
        for key, label in PERMISSIONS_CATALOG:
            is_enabled = key in current_perms
            if editable:
                var = ctk.BooleanVar(value=is_enabled)
                self._perm_vars[key] = var
                ctk.CTkCheckBox(
                    box,
                    text=label,
                    variable=var,
                    font=FONTS["small"],
                    text_color=COLORS["text_main"],
                    checkbox_width=18,
                    checkbox_height=18,
                    corner_radius=4,
                    border_width=2,
                    fg_color=COLORS["primary"],
                    hover_color=COLORS["primary_dark"],
                    border_color=COLORS["border"],
                ).pack(anchor="w", padx=14, pady=3)
            else:
                marker = "✓" if is_enabled else "✕"
                color = COLORS["success"] if is_enabled else COLORS["text_secondary"]
                ctk.CTkLabel(
                    box,
                    text=f"{marker}  {label}",
                    font=FONTS["small_bold"] if is_enabled else FONTS["small"],
                    text_color=color,
                    anchor="w",
                ).pack(fill="x", padx=14, pady=2)

        ctk.CTkFrame(box, height=8, fg_color="transparent").pack()

    # ------------------------------------------------------------------
    # FORMULARIO: REGISTRO DE NUEVO USUARIO
    # ------------------------------------------------------------------
    def _start_create_user(self):
        self.mode = "create"
        self.confirming_delete = False
        self._refresh_user_list()
        self._clear_detail_panel()

        scroll = ctk.CTkScrollableFrame(self.detail_card, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            scroll,
            text="Registrar Nuevo Usuario",
            font=FONTS["section_title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            scroll,
            text="Completa los datos personales y designa los permisos de acceso.",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 16))

        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="create_col")
        grid.grid_columnconfigure(1, weight=1, uniform="create_col")

        self.c_name = InputField(grid, label="Nombre completo", placeholder="EJ: DR. CARLOS PÉREZ")
        self.c_name.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.c_id_card = InputField(grid, label="Cédula de identidad", placeholder="EJ: 18450120 (8 a 9 dígitos)")
        self.c_id_card.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        self.c_email = InputField(grid, label="Correo electrónico", placeholder="CORREO@CONSULTORIO.COM")
        self.c_email.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.c_phone = InputField(grid, label="Teléfono", placeholder="0414-0000000")
        self.c_phone.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        self.c_specialty = InputField(grid, label="Especialidad / Área", placeholder="NEUMONOLOGÍA / ENFERMERÍA")
        self.c_specialty.grid(row=2, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.c_license = InputField(grid, label="Registro sanitario / Código", placeholder="MPPS-00000")
        self.c_license.grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        self.c_role = self._build_option_field(
            grid, "Rol asignado", ASSIGNABLE_ROLES, "ASISTENTE MÉDICO"
        )
        self.c_role.grid(row=3, column=0, sticky="ew", padx=(0, 10), pady=(0, 12))

        self.c_password = PasswordField(grid, label="Contraseña inicial", placeholder="Mínimo 6 caracteres")
        self.c_password.grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=(0, 12))

        self._build_permissions_section(
            scroll,
            current_perms=["CONSULTAS_CONTROL", "CITAS_GESTION", "HISTORIAS_CONSULTA"],
            editable=True,
        )

        self.create_feedback = ctk.CTkLabel(
            scroll,
            text="",
            font=FONTS["small"],
            text_color=COLORS["error"],
            anchor="w",
        )
        self.create_feedback.pack(fill="x", pady=(6, 6))

        actions = ctk.CTkFrame(scroll, fg_color="transparent")
        actions.pack(fill="x", pady=(4, 0))

        ctk.CTkButton(
            actions,
            text="Cancelar",
            height=40,
            width=120,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"],
            hover_color=COLORS["border"],
            text_color=COLORS["text_main"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["button"],
            command=self._cancel_create,
        ).pack(side="right", padx=(10, 0))

        PrimaryButton(
            actions,
            text="Registrar usuario",
            width=165,
            height=40,
            command=self._handle_create_user,
        ).pack(side="right")

    # ------------------------------------------------------------------
    # REPORTE DE USUARIOS (VISTA + EXPORTACIÓN .TXT)
    # ------------------------------------------------------------------
    def _show_report(self):
        self.mode = "report"
        self.confirming_delete = False
        self._refresh_user_list()
        self._clear_detail_panel()

        container = ctk.CTkFrame(self.detail_card, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        top = ctk.CTkFrame(container, fg_color="transparent")
        top.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            top,
            text="Reporte de Usuarios del Sistema",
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
            command=self._export_report_txt,
        ).pack(side="right", padx=(8, 0))

        PrimaryButton(
            top,
            text="Exportar PDF",
            width=130,
            height=36,
            command=self._export_report_pdf,
        ).pack(side="right")

        report_text = UserService.generate_users_report()
        self.report_box = ctk.CTkTextbox(
            container,
            font=("monospace", 12),
            fg_color=COLORS["bg_body"],
            text_color=COLORS["text_main"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=RADIUS["md"],
        )
        self.report_box.pack(fill="both", expand=True)
        self.report_box.insert("1.0", report_text)
        self.report_box.configure(state="disabled")

        self.report_feedback = ctk.CTkLabel(
            container,
            text="",
            font=FONTS["small"],
            text_color=COLORS["success"],
            anchor="w",
        )
        self.report_feedback.pack(fill="x", pady=(8, 0))

    def _export_report_txt(self):
        path = filedialog.asksaveasfilename(
            title="Guardar reporte de usuarios (TXT)",
            defaultextension=".txt",
            initialfile="reporte_usuarios_consultorio.txt",
            filetypes=[("Archivo de texto", "*.txt")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(UserService.generate_users_report())
        self.report_feedback.configure(text=f"TXT exportado en: {path}", text_color=COLORS["success"])

    def _export_report_pdf(self):
        path = filedialog.asksaveasfilename(
            title="Guardar reporte de usuarios (PDF)",
            defaultextension=".pdf",
            initialfile="reporte_usuarios_consultorio.pdf",
            filetypes=[("Documento PDF", "*.pdf")],
        )
        if not path:
            return
        ok, msg = PdfExportService.export_users_pdf(path)
        self.report_feedback.configure(
            text=msg,
            text_color=COLORS["success"] if ok else COLORS["error"],
        )

    # ------------------------------------------------------------------
    # HELPERS Y MANEJADORES DE ACCIONES
    # ------------------------------------------------------------------
    def _ask_delete_confirmation(self):
        self.confirming_delete = True
        self._render_user_detail()

    def _cancel_delete_confirmation(self):
        self.confirming_delete = False
        self._render_user_detail()

    def _handle_delete_user(self, user_id: int):
        ok, message = UserService.delete_user(user_id=user_id, acting_user=self.current_user)
        if not ok:
            self.confirming_delete = False
            self._render_user_detail(feedback_msg=message, feedback_error=True)
            return

        self.selected_user_id = None
        self._refresh_user_list()
        self._render_empty_detail(feedback_msg=message)

    def _cancel_create(self):
        if self.selected_user_id is not None:
            self._select_user(self.selected_user_id, editing=False)
        else:
            self._refresh_user_list()
            self._render_empty_detail()

    def _build_detail_field(self, parent, label: str, value: str, editable: bool) -> InputField:
        field = InputField(parent, label=label)
        field.set(value)
        if not editable:
            field.entry.configure(
                state="readonly",
                fg_color=COLORS["bg_body"],
                text_color=COLORS["text_main"],
            )
        return field

    def _build_option_field(self, parent, label: str, values: list[str], current: str) -> ctk.CTkFrame:
        field = SelectField(parent, values=values, label=label, height=42)
        field.set(current if current in values else values[0])
        field.option_menu = field
        return field

    def _selected_permissions(self) -> list[str]:
        return [key for key, var in self._perm_vars.items() if var.get()]

    def _handle_save_user(self, user_id: int):
        payload = {
            "name": self.f_name.get(),
            "idCard": self.f_id_card.get(),
            "email": self.f_email.get(),
            "phone": self.f_phone.get(),
            "specialty": self.f_specialty.get(),
            "license": self.f_license.get(),
            "role": self.f_role.option_menu.get(),
            "status": self.f_status.option_menu.get(),
            "permissions": self._selected_permissions(),
        }
        ok, message, updated = UserService.update_user(
            user_id=user_id,
            data=payload,
            acting_user=self.current_user,
        )
        if not ok:
            self.detail_feedback.configure(text=message, text_color=COLORS["error"])
            return

        if updated and updated["id"] == self.current_user.get("id"):
            self.current_user.update(updated)
            if self.on_current_user_updated:
                self.on_current_user_updated(self.current_user)

        self.mode = "view"
        self._refresh_user_list()
        self._render_user_detail(feedback_msg=message, feedback_error=False)

    def _handle_create_user(self):
        payload = {
            "name": self.c_name.get(),
            "idCard": self.c_id_card.get(),
            "email": self.c_email.get(),
            "phone": self.c_phone.get(),
            "specialty": self.c_specialty.get(),
            "license": self.c_license.get(),
            "role": self.c_role.option_menu.get(),
            "password": self.c_password.get(),
            "permissions": self._selected_permissions(),
        }
        ok, message, created = UserService.create_user(
            data=payload,
            acting_user=self.current_user,
        )
        if not ok:
            self.create_feedback.configure(text=message)
            return

        self.selected_user_id = created["id"]
        self.mode = "view"
        self._refresh_user_list()
        self._render_user_detail(feedback_msg=message, feedback_error=False)
