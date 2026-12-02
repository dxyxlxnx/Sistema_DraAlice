# views/auth_view.py
import customtkinter as ctk
from PIL import Image

from components import InputField, LinkButton, PasswordField, PrimaryButton
from config.settings import ASSETS_DIR
from config.theme import COLORS, FONTS, RADIUS
from services.auth_service import AuthService


class AuthView(ctk.CTkFrame):
    """
    Vista dividida:
    - Izquierda: Panel de marca con el logo del consultorio.
    - Derecha: Formulario de Inicio de Sesión (ID/cédula o correo) y
      recuperación de contraseña mediante preguntas de seguridad.
    """

    def __init__(self, master, on_auth_success):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        self.on_auth_success = on_auth_success
        self._recovery_identifier = ""
        self._recovery_questions: list[str] = []

        self.grid_columnconfigure(0, weight=30, uniform="split")
        self.grid_columnconfigure(1, weight=70, uniform="split")
        self.grid_rowconfigure(0, weight=1)

        self._build_left_brand_panel()
        self._build_right_form_panel()

    # ------------------------------------------------------------------
    # PANEL IZQUIERDO: LOGO DEL CONSULTORIO
    # ------------------------------------------------------------------
    def _build_left_brand_panel(self):
        left_panel = ctk.CTkFrame(
            self,
            fg_color=COLORS["primary_dark"],
            corner_radius=0,
        )
        left_panel.grid(row=0, column=0, sticky="nsew")

        center_box = ctk.CTkFrame(left_panel, fg_color="transparent")
        center_box.place(relx=0.5, rely=0.5, anchor="center")

        logo_path = ASSETS_DIR / "logo.png"
        if logo_path.exists():
            pil_image = Image.open(logo_path)
            self._logo_img = ctk.CTkImage(light_image=pil_image, size=(280, 180))
            logo_widget = ctk.CTkLabel(center_box, image=self._logo_img, text="")
        else:
            logo_widget = ctk.CTkFrame(
                center_box,
                width=120,
                height=120,
                corner_radius=RADIUS["xl"],
                fg_color=COLORS["primary"],
                border_width=2,
                border_color=COLORS["primary_light"],
            )
            logo_widget.pack_propagate(False)
            ctk.CTkLabel(
                logo_widget,
                text="LOGO\nCONSULTORIO",
                font=FONTS["label"],
                text_color=COLORS["white"],
            ).place(relx=0.5, rely=0.5, anchor="center")

        logo_widget.pack(pady=(0, 24))

        ctk.CTkLabel(
            center_box,
            text="Sistema de Gestión\nClínica",
            font=FONTS["brand_title"],
            text_color=COLORS["white"],
            justify="center",
        ).pack(pady=(0, 10))

        ctk.CTkLabel(
            center_box,
            text="Administración de pacientes, citas\ne historial médico en un solo lugar.",
            font=FONTS["subtitle"],
            text_color=COLORS["primary_light"],
            justify="center",
        ).pack()

    # ------------------------------------------------------------------
    # PANEL DERECHO: TARJETA DINÁMICA (LOGIN / RECUPERACIÓN)
    # ------------------------------------------------------------------
    def _build_right_form_panel(self):
        right_panel = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_body"],
            corner_radius=0,
        )
        right_panel.grid(row=0, column=1, sticky="nsew")

        self.card = ctk.CTkFrame(
            right_panel,
            width=440,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.card.place(relx=0.5, rely=0.5, anchor="center")

        self.inner = ctk.CTkFrame(self.card, fg_color="transparent", width=376)
        self.inner.pack(padx=32, pady=28, fill="both", expand=True)

        self._render_login_form()

    def _clear_inner(self):
        for child in self.inner.winfo_children():
            child.destroy()

    # ------------------------------------------------------------------
    # FORMULARIO 1: INICIO DE SESIÓN (ID O CORREO + CONTRASEÑA)
    # ------------------------------------------------------------------
    def _render_login_form(self, initial_feedback: str = "", is_error: bool = False):
        self._clear_inner()

        ctk.CTkLabel(
            self.inner,
            text="Inicia sesión en tu cuenta",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
        ).pack(pady=(0, 4))

        ctk.CTkLabel(
            self.inner,
            text="Ingresa con tu cédula (ID) o correo electrónico.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
        ).pack(pady=(0, 22))

        self.identifier_field = InputField(
            self.inner,
            label="Cédula (ID) o Correo electrónico",
            placeholder="14582390 o correo@consultorio.com",
        )
        self.identifier_field.pack(fill="x", pady=(0, 14))

        self.password_field = PasswordField(
            self.inner,
            label="Contraseña",
            placeholder="••••••••",
        )
        self.password_field.pack(fill="x", pady=(0, 14))

        self.identifier_field.entry.bind("<Return>", lambda _e: self._handle_login())
        self.password_field.entry.bind("<Return>", lambda _e: self._handle_login())

        options_row = ctk.CTkFrame(self.inner, fg_color="transparent")
        options_row.pack(fill="x", pady=(2, 18))

        self.remember_chk = ctk.CTkCheckBox(
            options_row,
            text="Recordarme por 30 días",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            checkbox_width=18,
            checkbox_height=18,
            corner_radius=4,
            border_width=2,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_dark"],
            border_color=COLORS["border"],
        )
        self.remember_chk.pack(side="left")

        LinkButton(
            options_row,
            text="¿Olvidaste tu contraseña?",
            command=self._render_recovery_step_1,
        ).pack(side="right")

        PrimaryButton(
            self.inner,
            text="Iniciar sesión",
            command=self._handle_login,
        ).pack(fill="x")

        self.feedback_label = ctk.CTkLabel(
            self.inner,
            text=initial_feedback,
            font=FONTS["small"],
            text_color=COLORS["error"] if is_error else COLORS["success"],
            wraplength=360,
            justify="center",
        )
        self.feedback_label.pack(pady=(12, 0))

        # Referencia discreta para pruebas rápidas en la expoferia
        ctk.CTkLabel(
            self.inner,
            text="Acceso demo: 14582390 (Dra. Alice)  •  Clave: 123456",
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
        ).pack(pady=(10, 0))

    # ------------------------------------------------------------------
    # FORMULARIO 2: RECUPERACIÓN CON PREGUNTAS DE SEGURIDAD
    # ------------------------------------------------------------------
    def _render_recovery_step_1(self):
        self._clear_inner()

        ctk.CTkLabel(
            self.inner,
            text="Recuperar contraseña",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
        ).pack(pady=(0, 4))

        ctk.CTkLabel(
            self.inner,
            text="Paso 1 de 2: Ingresa tu cédula (ID) o correo\npara cargar tus preguntas de seguridad.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            justify="center",
        ).pack(pady=(0, 20))

        self.rec_id_field = InputField(
            self.inner,
            label="Cédula (ID) o Correo electrónico",
            placeholder="14582390 o correo@consultorio.com",
        )
        self.rec_id_field.pack(fill="x", pady=(0, 16))
        self.rec_id_field.entry.bind("<Return>", lambda _e: self._handle_lookup_account())

        PrimaryButton(
            self.inner,
            text="Continuar a preguntas de seguridad",
            command=self._handle_lookup_account,
        ).pack(fill="x")

        self.feedback_label = ctk.CTkLabel(
            self.inner,
            text="",
            font=FONTS["small"],
            text_color=COLORS["error"],
            wraplength=360,
            justify="center",
        )
        self.feedback_label.pack(pady=(10, 0))

        LinkButton(
            self.inner,
            text="← Volver al inicio de sesión",
            command=self._render_login_form,
        ).pack(pady=(10, 0))

    def _render_recovery_step_2(self):
        self._clear_inner()

        ctk.CTkLabel(
            self.inner,
            text="Preguntas de seguridad",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
        ).pack(pady=(0, 4))

        ctk.CTkLabel(
            self.inner,
            text="Paso 2 de 2: Responde tus preguntas y define\nuna nueva contraseña.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            justify="center",
        ).pack(pady=(0, 16))

        self.answer_fields: list[InputField] = []
        for idx, question in enumerate(self._recovery_questions, start=1):
            field = InputField(
                self.inner,
                label=f"{idx}. {question}",
                placeholder="Tu respuesta",
            )
            field.pack(fill="x", pady=(0, 10))
            self.answer_fields.append(field)

        self.new_pass_field = PasswordField(
            self.inner,
            label="Nueva contraseña",
            placeholder="Mínimo 6 caracteres",
        )
        self.new_pass_field.pack(fill="x", pady=(0, 10))

        self.confirm_pass_field = PasswordField(
            self.inner,
            label="Confirmar nueva contraseña",
            placeholder="Repite la nueva contraseña",
        )
        self.confirm_pass_field.pack(fill="x", pady=(0, 14))

        PrimaryButton(
            self.inner,
            text="Restablecer contraseña",
            command=self._handle_recover_password,
        ).pack(fill="x")

        self.feedback_label = ctk.CTkLabel(
            self.inner,
            text="",
            font=FONTS["small"],
            text_color=COLORS["error"],
            wraplength=360,
            justify="center",
        )
        self.feedback_label.pack(pady=(10, 0))

        LinkButton(
            self.inner,
            text="← Volver al inicio de sesión",
            command=self._render_login_form,
        ).pack(pady=(8, 0))

    # ------------------------------------------------------------------
    # LÓGICA DE INTERACCIÓN
    # ------------------------------------------------------------------
    def _show_feedback(self, message: str, is_error: bool = True):
        color = COLORS["error"] if is_error else COLORS["success"]
        self.feedback_label.configure(text=message, text_color=color)

    def _handle_login(self):
        ok, message, user = AuthService.login(
            self.identifier_field.get(),
            self.password_field.get(),
        )
        if not ok:
            self._show_feedback(message, is_error=True)
            return

        self.on_auth_success(user=user)

    def _handle_lookup_account(self):
        identifier = self.rec_id_field.get()
        ok, message, questions = AuthService.get_security_questions(identifier)
        if not ok:
            self._show_feedback(message, is_error=True)
            return

        self._recovery_identifier = identifier
        self._recovery_questions = questions
        self._render_recovery_step_2()

    def _handle_recover_password(self):
        answers = [f.get() for f in self.answer_fields]
        new_pass = self.new_pass_field.get()
        confirm_pass = self.confirm_pass_field.get()

        if new_pass != confirm_pass:
            self._show_feedback("Las contraseñas nuevas no coinciden.", is_error=True)
            return

        ok, message = AuthService.recover_password(
            self._recovery_identifier,
            answers,
            new_pass,
        )
        if not ok:
            self._show_feedback(message, is_error=True)
            return

        self._render_login_form(initial_feedback=message, is_error=False)
