# views/xray_viewer_view.py
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
from typing import Optional
import customtkinter as ctk
from PIL import ImageTk

from components import DatePickerField, InputField, PrimaryButton, SelectField
from config.theme import COLORS, FONTS, RADIUS
from services.image_service import (
    RESIZE_OPTIONS,
    SUPPORTED_OUTPUT_FORMATS,
    ImageService,
)
from services.patient_service import PatientService


class XRayViewerView(ctk.CTkFrame):
    """
    Módulo Visor de Imágenes Médicas y Convertidor de Formatos:
    - Galería filtrable por paciente (metadatos ligeros vinculados a PatRec).
    - Visor diagnóstico oscuro con Zoom, Brillo, Contraste, Negativo y Rotación.
    - Importador con optimización automática a WEBP/JPEG/PNG en storage/rx_images/.
    - Convertidor ligero de formatos con métricas de ahorro de almacenamiento.
    """

    def __init__(self, master):
        super().__init__(master, fg_color=COLORS["bg_body"], corner_radius=0)
        self.filter_patient_id: Optional[int] = None
        self.selected_img_id: Optional[int] = None
        self.right_mode: str = "viewer"  # "viewer" | "import" | "converter"

        # Estado de ajustes del visor
        self.zoom: float = 1.0
        self.brightness: float = 1.0
        self.contrast: float = 1.0
        self.invert: bool = False
        self.rotation: int = 0
        self.pan_x: float = 0.0
        self.pan_y: float = 0.0
        self._drag_last_x: int = 0
        self._drag_last_y: int = 0
        self._tk_photo: Optional[ImageTk.PhotoImage] = None
        self._canvas_img_id: Optional[int] = None
        self.canvas: Optional[tk.Canvas] = None

        # Rutas temporales para importar / convertir
        self._import_src_path: str = ""
        self._conv_src_path: str = ""

        self._build_header()
        self._build_body()

        # Cargar galería y abrir la primera placa demo automáticamente
        initial_imgs = ImageService.list_images()
        if initial_imgs:
            self.selected_img_id = initial_imgs[0]["id"]
        self._refresh_gallery()
        self._render_viewer()

    # ------------------------------------------------------------------
    # ENCABEZADO DEL MÓDULO
    # ------------------------------------------------------------------
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(22, 12))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_col,
            text="Visor de Imágenes Médicas (Rx)",
            font=FONTS["title"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            title_col,
            text="Visualización de placas de Rx de tórax, vinculación a expediente y convertidor ligero de formatos.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        PrimaryButton(
            header,
            text="+ Importar placa Rx",
            width=165,
            height=38,
            command=self._open_import_panel,
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            header,
            text="Convertidor de formatos",
            width=185,
            height=38,
            corner_radius=RADIUS["md"],
            fg_color=COLORS["white"],
            hover_color=COLORS["border"],
            text_color=COLORS["primary_dark"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["button"],
            command=lambda: self._open_converter_panel(prefill_current=False),
        ).pack(side="right")

    # ------------------------------------------------------------------
    # CUERPO DIVIDIDO: GALERÍA (IZQUIERDA) + VISOR/HERRAMIENTAS (DERECHA)
    # ------------------------------------------------------------------
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=32, pady=(0, 24))
        body.grid_columnconfigure(0, weight=32, uniform="rx_split")
        body.grid_columnconfigure(1, weight=68, uniform="rx_split")
        body.grid_rowconfigure(0, weight=1)

        # Panel izquierdo: filtro de paciente + listado de placas
        left_card = ctk.CTkFrame(
            body,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        filter_box = ctk.CTkFrame(left_card, fg_color="transparent")
        filter_box.pack(fill="x", padx=14, pady=(14, 8))

        patients = PatientService.list_patients()
        self._filter_map: dict[str, Optional[int]] = {"Todos los pacientes": None}
        for p in patients:
            lbl = f"{p['name']} ({p['idCard']})"
            self._filter_map[lbl] = p["id"]

        self.patient_filter = SelectField(
            filter_box,
            values=list(self._filter_map.keys()),
            label="Filtrar por paciente",
            height=36,
            command=self._on_filter_patient,
        )
        self.patient_filter.set("Todos los pacientes")
        self.patient_filter.pack(fill="x")

        self.gallery_count = ctk.CTkLabel(
            left_card,
            text="",
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        )
        self.gallery_count.pack(fill="x", padx=16, pady=(2, 4))

        self.gallery_scroll = ctk.CTkScrollableFrame(
            left_card,
            fg_color="transparent",
            corner_radius=0,
        )
        self.gallery_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 12))

        # Panel derecho: visor / importador / convertidor
        self.right_card = ctk.CTkFrame(
            body,
            fg_color=COLORS["white"],
            corner_radius=RADIUS["lg"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.right_card.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

    # ------------------------------------------------------------------
    # GALERÍA DE PLACAS RX
    # ------------------------------------------------------------------
    def _on_filter_patient(self, label: str):
        self.filter_patient_id = self._filter_map.get(label, None)
        self._refresh_gallery()

    def _refresh_gallery(self):
        for child in self.gallery_scroll.winfo_children():
            child.destroy()

        images = ImageService.list_images(self.filter_patient_id)
        self.gallery_count.configure(text=f"{len(images)} placa(s) almacenada(s)")

        if not images:
            ctk.CTkLabel(
                self.gallery_scroll,
                text="No hay placas Rx para este paciente.",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
            ).pack(pady=28)
            return

        for rec in images:
            self._build_gallery_item(rec)

    def _build_gallery_item(self, rec: dict):
        img_id = rec["id"]
        is_sel = img_id == self.selected_img_id and self.right_mode == "viewer"

        card = ctk.CTkFrame(
            self.gallery_scroll,
            fg_color="#eff6ff" if is_sel else COLORS["bg_body"],
            corner_radius=RADIUS["md"],
            border_width=2 if is_sel else 1,
            border_color=COLORS["primary"] if is_sel else COLORS["border"],
            cursor="hand2",
        )
        card.pack(fill="x", padx=4, pady=5)

        inner = ctk.CTkFrame(card, fg_color="transparent", cursor="hand2")
        inner.pack(fill="x", padx=12, pady=10)

        t_lbl = ctk.CTkLabel(
            inner,
            text=rec["title"],
            font=FONTS["small_bold"],
            text_color=COLORS["primary_dark"],
            anchor="w",
            wraplength=230,
            justify="left",
            cursor="hand2",
        )
        t_lbl.pack(fill="x")

        p_lbl = ctk.CTkLabel(
            inner,
            text=f"{rec['patientName']}  •  C.I: {rec['patientIdCard']}",
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            cursor="hand2",
        )
        p_lbl.pack(fill="x", pady=(3, 4))

        badges = ctk.CTkFrame(inner, fg_color="transparent", cursor="hand2")
        badges.pack(fill="x")

        fmt_b = ctk.CTkFrame(badges, fg_color="#dbeafe", corner_radius=5, cursor="hand2")
        fmt_b.pack(side="left", padx=(0, 6))
        fmt_l = ctk.CTkLabel(
            fmt_b,
            text=f"{rec['format']} • {rec['sizeKb']} KB",
            font=FONTS["tiny_bold"],
            text_color=COLORS["primary_dark"],
            cursor="hand2",
        )
        fmt_l.pack(padx=6, pady=1)

        is_norm = rec.get("isNormal") == "SI"
        st_bg = "#dcfce7" if is_norm else "#fef3c7"
        st_fg = COLORS["success"] if is_norm else "#92400e"
        st_txt = "NORMAL" if is_norm else "REVISAR"
        st_b = ctk.CTkFrame(badges, fg_color=st_bg, corner_radius=5, cursor="hand2")
        st_b.pack(side="left")
        st_l = ctk.CTkLabel(st_b, text=st_txt, font=FONTS["tiny_bold"], text_color=st_fg, cursor="hand2")
        st_l.pack(padx=6, pady=1)

        d_lbl = ctk.CTkLabel(
            badges,
            text=rec["takenDate"],
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
            cursor="hand2",
        )
        d_lbl.pack(side="right")

        for w in (card, inner, t_lbl, p_lbl, badges, fmt_b, fmt_l, st_b, st_l, d_lbl):
            w.bind("<Button-1>", lambda _e, tid=img_id: self._select_image(tid))

    def _select_image(self, img_id: int):
        self.selected_img_id = img_id
        self.right_mode = "viewer"
        self._reset_viewer_params(render=False)
        self._refresh_gallery()
        self._render_viewer()

    # ------------------------------------------------------------------
    # PANEL DERECHO 1: VISOR DIAGNÓSTICO DE RX
    # ------------------------------------------------------------------
    def _clear_right(self):
        for child in self.right_card.winfo_children():
            child.destroy()

    def _reset_viewer_params(self, render: bool = True):
        self.zoom = 1.0
        self.brightness = 1.0
        self.contrast = 1.0
        self.invert = False
        self.rotation = 0
        self.pan_x = 0.0
        self.pan_y = 0.0
        if render:
            self._render_viewer()

    def _render_viewer(self, feedback_msg: str = ""):
        self.right_mode = "viewer"
        self._clear_right()

        rec = ImageService.get_by_id(self.selected_img_id) if self.selected_img_id else None
        if rec is None:
            ctk.CTkLabel(
                self.right_card,
                text="Selecciona una placa Rx de la galería o importa una nueva imagen.",
                font=FONTS["subtitle"],
                text_color=COLORS["text_secondary"],
            ).place(relx=0.5, rely=0.5, anchor="center")
            return

        wrapper = ctk.CTkFrame(self.right_card, fg_color="transparent")
        wrapper.pack(fill="both", expand=True, padx=16, pady=14)

        # Barra de herramientas del visor
        toolbar = ctk.CTkFrame(
            wrapper,
            fg_color=COLORS["bg_body"],
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color=COLORS["border"],
        )
        toolbar.pack(fill="x", pady=(0, 8))

        tb_in = ctk.CTkFrame(toolbar, fg_color="transparent")
        tb_in.pack(fill="x", padx=10, pady=8)

        self._tool_btn(tb_in, "Zoom -", lambda: self._adjust_zoom(-0.2), width=66).pack(side="left", padx=(0, 4))
        self.zoom_lbl = ctk.CTkLabel(
            tb_in,
            text=f"{int(self.zoom * 100)}%",
            font=FONTS["tiny_bold"],
            text_color=COLORS["primary_dark"],
            width=44,
        )
        self.zoom_lbl.pack(side="left")
        self._tool_btn(tb_in, "Zoom +", lambda: self._adjust_zoom(0.2), width=66).pack(side="left", padx=(4, 10))

        self._tool_btn(tb_in, "Rotar 90°", self._rotate_90, width=78).pack(side="left", padx=(0, 6))
        self.inv_btn = self._tool_btn(
            tb_in,
            "Negativo: ON" if self.invert else "Negativo",
            self._toggle_invert,
            width=96,
            active=self.invert,
        )
        self.inv_btn.pack(side="left", padx=(0, 6))
        self._tool_btn(tb_in, "Restablecer", self._reset_viewer_params, width=90).pack(side="left")

        ctk.CTkButton(
            tb_in,
            text="Convertir placa",
            width=112,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["white"],
            hover_color="#dbeafe",
            text_color=COLORS["primary_dark"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["tiny_bold"],
            command=lambda: self._open_converter_panel(prefill_current=True),
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            tb_in,
            text="Pantalla completa",
            width=128,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_dark"],
            text_color=COLORS["white"],
            font=FONTS["tiny_bold"],
            command=lambda r=rec: self._open_fullscreen_viewer(r),
        ).pack(side="right")

        # Controles de Brillo y Contraste
        sliders = ctk.CTkFrame(wrapper, fg_color="transparent")
        sliders.pack(fill="x", pady=(0, 8))
        sliders.grid_columnconfigure(0, weight=1, uniform="sl")
        sliders.grid_columnconfigure(1, weight=1, uniform="sl")

        b_box = ctk.CTkFrame(sliders, fg_color="transparent")
        b_box.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(b_box, text="Brillo", font=FONTS["tiny_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(2, 8))
        self.bright_slider = ctk.CTkSlider(
            b_box, from_=0.4, to=1.8, number_of_steps=28,
            button_color=COLORS["primary"], progress_color=COLORS["primary"],
            command=self._on_brightness_change,
        )
        self.bright_slider.set(self.brightness)
        self.bright_slider.pack(side="left", fill="x", expand=True)

        c_box = ctk.CTkFrame(sliders, fg_color="transparent")
        c_box.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        ctk.CTkLabel(c_box, text="Contraste", font=FONTS["tiny_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(2, 8))
        self.contrast_slider = ctk.CTkSlider(
            c_box, from_=0.4, to=2.0, number_of_steps=32,
            button_color=COLORS["primary"], progress_color=COLORS["primary"],
            command=self._on_contrast_change,
        )
        self.contrast_slider.set(self.contrast)
        self.contrast_slider.pack(side="left", fill="x", expand=True)

        # Viewport diagnóstico oscuro interactivo (Canvas con pan libre y zoom por scroll)
        vp_frame = ctk.CTkFrame(
            wrapper,
            fg_color="#0f172a",
            corner_radius=RADIUS["md"],
        )
        vp_frame.pack(fill="both", expand=True, pady=(0, 8))

        self.canvas = tk.Canvas(
            vp_frame,
            bg="#0f172a",
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.canvas.pack(fill="both", expand=True, padx=6, pady=(6, 2))

        ctk.CTkLabel(
            vp_frame,
            text="Rueda del mouse: Zoom  •  Clic izquierdo + arrastrar: Mover libremente  •  Doble clic: Centrar",
            font=FONTS["tiny_bold"],
            text_color="#94a3b8",
        ).pack(pady=(0, 4))

        # Eventos de movimiento libre (pan) y zoom con rueda (Windows/macOS + Linux X11)
        self.canvas.bind("<ButtonPress-1>", self._on_pan_start)
        self.canvas.bind("<B1-Motion>", self._on_pan_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_pan_end)
        self.canvas.bind("<Double-Button-1>", lambda _e: self._reset_view_position())
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind("<Button-4>", lambda _e: self._adjust_zoom(0.15))
        self.canvas.bind("<Button-5>", lambda _e: self._adjust_zoom(-0.15))
        self.canvas.bind("<Configure>", lambda _e: self._reposition_canvas_image())

        self._canvas_img_id = None
        self._update_viewport_image(rec["filePath"])

        # Tarjeta de metadatos clínicos al pie
        meta = ctk.CTkFrame(
            wrapper,
            fg_color=COLORS["bg_body"],
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color=COLORS["border"],
        )
        meta.pack(fill="x")

        m_in = ctk.CTkFrame(meta, fg_color="transparent")
        m_in.pack(fill="x", padx=14, pady=10)

        ctk.CTkLabel(
            m_in,
            text=f"{rec['title']}   •   {rec['patientName']} (C.I: {rec['patientIdCard']})",
            font=FONTS["label"],
            text_color=COLORS["primary_dark"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            m_in,
            text=(
                f"Proveniencia: {rec.get('patientOrigin', '—')}  |  Fecha: {rec['takenDate']}  |  "
                f"Archivo: {rec['format']} ({rec['sizeKb']} KB, {rec['dimensions']})  |  Normal: {rec['isNormal']}"
            ),
            font=FONTS["tiny_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", pady=(2, 4))

        ctk.CTkLabel(
            m_in,
            text=f"Hallazgos: {rec.get('findings') or '—'}",
            font=FONTS["small"],
            text_color=COLORS["text_main"],
            anchor="w",
            wraplength=600,
            justify="left",
        ).pack(fill="x")

        if feedback_msg:
            ctk.CTkLabel(
                m_in,
                text=feedback_msg,
                font=FONTS["small_bold"],
                text_color=COLORS["success"],
                anchor="w",
            ).pack(fill="x", pady=(4, 0))

    def _tool_btn(self, parent, text: str, command, width: int = 80, active: bool = False):
        return ctk.CTkButton(
            parent,
            text=text,
            width=width,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["primary"] if active else COLORS["white"],
            hover_color=COLORS["primary_dark"] if active else "#dbeafe",
            text_color=COLORS["white"] if active else COLORS["primary_dark"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["tiny_bold"],
            command=command,
        )

    def _update_viewport_image(self, file_path: str):
        if self.canvas is None or not self.canvas.winfo_exists():
            return

        pil_img = ImageService.process_for_viewer(
            file_path=file_path,
            base_max_size=(560, 380),
            zoom=self.zoom,
            brightness=self.brightness,
            contrast=self.contrast,
            invert=self.invert,
            rotation=self.rotation,
        )
        self.canvas.delete("all")
        self._canvas_img_id = None

        if pil_img is None:
            cw = max(200, self.canvas.winfo_width())
            ch = max(160, self.canvas.winfo_height())
            self.canvas.create_text(
                cw // 2,
                ch // 2,
                text="No se pudo cargar la imagen desde disco.",
                fill="#ffffff",
                font=FONTS["subtitle"],
            )
            return

        self._tk_photo = ImageTk.PhotoImage(pil_img)
        cx = max(280, self.canvas.winfo_width()) / 2 + self.pan_x
        cy = max(190, self.canvas.winfo_height()) / 2 + self.pan_y
        self._canvas_img_id = self.canvas.create_image(cx, cy, image=self._tk_photo, anchor="center")

    def _reposition_canvas_image(self):
        if self.canvas is None or self._canvas_img_id is None:
            return
        cx = self.canvas.winfo_width() / 2 + self.pan_x
        cy = self.canvas.winfo_height() / 2 + self.pan_y
        self.canvas.coords(self._canvas_img_id, cx, cy)

    def _on_pan_start(self, event):
        self._drag_last_x = event.x
        self._drag_last_y = event.y
        if self.canvas:
            self.canvas.configure(cursor="fleur")

    def _on_pan_move(self, event):
        if self.canvas is None or self._canvas_img_id is None:
            return
        dx = event.x - self._drag_last_x
        dy = event.y - self._drag_last_y
        self._drag_last_x = event.x
        self._drag_last_y = event.y
        self.pan_x += dx
        self.pan_y += dy
        self.canvas.move(self._canvas_img_id, dx, dy)

    def _on_pan_end(self, _event=None):
        if self.canvas:
            self.canvas.configure(cursor="hand2")

    def _on_mouse_wheel(self, event):
        if event.delta > 0:
            self._adjust_zoom(0.15)
        elif event.delta < 0:
            self._adjust_zoom(-0.15)

    def _reset_view_position(self):
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.zoom_lbl.configure(text="100%")
        self._refresh_current_image_only()

    def _refresh_current_image_only(self):
        rec = ImageService.get_by_id(self.selected_img_id) if self.selected_img_id else None
        if rec:
            self._update_viewport_image(rec["filePath"])

    def _adjust_zoom(self, delta: float):
        self.zoom = round(min(4.0, max(0.4, self.zoom + delta)), 2)
        self.zoom_lbl.configure(text=f"{int(self.zoom * 100)}%")
        self._refresh_current_image_only()

    def _rotate_90(self):
        self.rotation = (self.rotation + 90) % 360
        self._refresh_current_image_only()

    def _toggle_invert(self):
        self.invert = not self.invert
        self.inv_btn.configure(
            text="Negativo: ON" if self.invert else "Negativo",
            fg_color=COLORS["primary"] if self.invert else COLORS["white"],
            text_color=COLORS["white"] if self.invert else COLORS["primary_dark"],
        )
        self._refresh_current_image_only()

    def _on_brightness_change(self, val: float):
        self.brightness = float(val)
        self._refresh_current_image_only()

    def _on_contrast_change(self, val: float):
        self.contrast = float(val)
        self._refresh_current_image_only()

    def _open_fullscreen_viewer(self, rec: dict):
        _FullscreenXRayWindow(
            master=self,
            record=rec,
            zoom=self.zoom,
            brightness=self.brightness,
            contrast=self.contrast,
            invert=self.invert,
            rotation=self.rotation,
        )

    # ------------------------------------------------------------------
    # PANEL DERECHO 2: IMPORTAR PLACA RX Y OPTIMIZAR EN DISCO
    # ------------------------------------------------------------------
    def _open_import_panel(self):
        self.right_mode = "import"
        self._import_src_path = ""
        self._refresh_gallery()
        self._clear_right()

        scroll = ctk.CTkScrollableFrame(self.right_card, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=22, pady=18)

        top = ctk.CTkFrame(scroll, fg_color="transparent")
        top.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(top, text="Importar Placa Rx al Expediente", font=FONTS["section_title"], text_color=COLORS["primary_dark"], anchor="w").pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            top, text="← Volver al visor", width=130, height=32, corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"], hover_color=COLORS["border"], text_color=COLORS["primary_dark"],
            font=FONTS["small_bold"], command=self._render_viewer,
        ).pack(side="right")

        # Selección de archivo local
        file_row = ctk.CTkFrame(scroll, fg_color=COLORS["bg_body"], corner_radius=RADIUS["md"], border_width=1, border_color=COLORS["border"])
        file_row.pack(fill="x", pady=(0, 14))
        self.imp_file_lbl = ctk.CTkLabel(file_row, text="Ningún archivo seleccionado (.png, .jpg, .bmp, .webp, .tif)", font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w")
        self.imp_file_lbl.pack(side="left", fill="x", expand=True, padx=12, pady=10)
        PrimaryButton(file_row, text="Elegir imagen", width=125, height=32, command=self._pick_import_file).pack(side="right", padx=10, pady=8)

        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="imp_g")
        grid.grid_columnconfigure(1, weight=1, uniform="imp_g")

        patients = PatientService.list_patients()
        self._imp_pat_map = {f"ID #{p['id']} — {p['name']} ({p['idCard']})": p for p in patients}
        pat_labels = list(self._imp_pat_map.keys()) or ["Sin pacientes"]
        self.imp_patient = SelectField(grid, values=pat_labels, label="Paciente asociado *", height=42)
        self.imp_patient.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        self.imp_title = InputField(grid, label="Título del estudio", placeholder="EJ: RX DE TÓRAX PA — CONTROL")
        self.imp_title.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(0, 12))

        self.imp_date = DatePickerField(grid, label="Fecha del estudio")
        self.imp_date.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(0, 12))

        self.imp_normal = SelectField(grid, values=["NO ESPECIFICADO", "SI", "NO"], label="¿Resultado normal?", height=42)
        self.imp_normal.grid(row=2, column=0, sticky="ew", padx=(0, 8), pady=(0, 12))

        self.imp_format = SelectField(grid, values=SUPPORTED_OUTPUT_FORMATS, label="Formato optimizado en disco", height=42)
        self.imp_format.set("WEBP")
        self.imp_format.grid(row=2, column=1, sticky="ew", padx=(8, 0), pady=(0, 12))

        ctk.CTkLabel(scroll, text="Hallazgos / Observaciones", font=FONTS["label"], text_color=COLORS["text_main"], anchor="w").pack(fill="x", pady=(0, 6))
        self.imp_findings = ctk.CTkTextbox(scroll, height=74, corner_radius=RADIUS["md"], fg_color=COLORS["white"], border_color=COLORS["border"], border_width=1, text_color=COLORS["text_main"], font=FONTS["input"])
        self.imp_findings.pack(fill="x", pady=(0, 10))

        self.imp_feedback = ctk.CTkLabel(scroll, text="", font=FONTS["small_bold"], text_color=COLORS["error"], anchor="w")
        self.imp_feedback.pack(fill="x", pady=(0, 10))

        PrimaryButton(scroll, text="Importar, optimizar y abrir en visor", command=self._handle_import).pack(fill="x")

    def _pick_import_file(self):
        path = filedialog.askopenfilename(
            title="Seleccionar imagen médica (Rx)",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff")],
        )
        if path:
            self._import_src_path = path
            size_kb = round(Path(path).stat().st_size / 1024, 1)
            self.imp_file_lbl.configure(text=f"{Path(path).name}  ({size_kb} KB)", text_color=COLORS["text_main"])

    def _handle_import(self):
        if not self._import_src_path:
            self.imp_feedback.configure(text="Selecciona primero un archivo de imagen.", text_color=COLORS["error"])
            return
        patient = self._imp_pat_map.get(self.imp_patient.get())
        if not patient:
            self.imp_feedback.configure(text="Selecciona un paciente válido.", text_color=COLORS["error"])
            return

        ok, msg, record = ImageService.import_rx_image(
            source_path=self._import_src_path,
            patient=patient,
            title=self.imp_title.get(),
            taken_date=self.imp_date.get(),
            is_normal=self.imp_normal.get(),
            findings=self.imp_findings.get("1.0", "end").strip(),
            target_format=self.imp_format.get(),
        )
        if not ok:
            self.imp_feedback.configure(text=msg, text_color=COLORS["error"])
            return

        self.selected_img_id = record["id"]
        self._reset_viewer_params(render=False)
        self._refresh_gallery()
        self._render_viewer(feedback_msg=msg)

    # ------------------------------------------------------------------
    # PANEL DERECHO 3: CONVERTIDOR LIGERO DE FORMATOS
    # ------------------------------------------------------------------
    def _open_converter_panel(self, prefill_current: bool = False):
        self.right_mode = "converter"
        self._conv_src_path = ""
        if prefill_current and self.selected_img_id:
            rec = ImageService.get_by_id(self.selected_img_id)
            if rec:
                self._conv_src_path = rec["filePath"]

        self._refresh_gallery()
        self._clear_right()

        scroll = ctk.CTkScrollableFrame(self.right_card, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=22, pady=18)

        top = ctk.CTkFrame(scroll, fg_color="transparent")
        top.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(top, text="Convertidor Ligero de Formatos de Imagen", font=FONTS["section_title"], text_color=COLORS["primary_dark"], anchor="w").pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            top, text="← Volver al visor", width=130, height=32, corner_radius=RADIUS["md"],
            fg_color=COLORS["bg_body"], hover_color=COLORS["border"], text_color=COLORS["primary_dark"],
            font=FONTS["small_bold"], command=self._render_viewer,
        ).pack(side="right")

        ctk.CTkLabel(
            scroll,
            text="Convierte placas médicas (PNG/BMP/JPG/TIFF) a formatos ligeros (WEBP / JPEG) para minimizar el consumo de almacenamiento local.",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            wraplength=580,
            justify="left",
        ).pack(fill="x", pady=(0, 14))

        src_row = ctk.CTkFrame(scroll, fg_color=COLORS["bg_body"], corner_radius=RADIUS["md"], border_width=1, border_color=COLORS["border"])
        src_row.pack(fill="x", pady=(0, 14))

        src_text = (
            f"{Path(self._conv_src_path).name} ({round(Path(self._conv_src_path).stat().st_size / 1024, 1)} KB)"
            if self._conv_src_path and Path(self._conv_src_path).exists()
            else "Ninguna imagen seleccionada"
        )
        self.conv_src_lbl = ctk.CTkLabel(src_row, text=src_text, font=FONTS["small"], text_color=COLORS["text_main"], anchor="w")
        self.conv_src_lbl.pack(side="left", fill="x", expand=True, padx=12, pady=10)
        PrimaryButton(src_row, text="Elegir archivo", width=125, height=32, command=self._pick_conv_file).pack(side="right", padx=10, pady=8)

        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.pack(fill="x", pady=(0, 14))
        grid.grid_columnconfigure(0, weight=1, uniform="cv_g")
        grid.grid_columnconfigure(1, weight=1, uniform="cv_g")

        self.conv_fmt = SelectField(grid, values=SUPPORTED_OUTPUT_FORMATS, label="Formato de salida", height=42)
        self.conv_fmt.set("WEBP")
        self.conv_fmt.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.conv_resize = SelectField(grid, values=RESIZE_OPTIONS, label="Resolución máxima", height=42)
        self.conv_resize.set("1280 px")
        self.conv_resize.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        q_row = ctk.CTkFrame(scroll, fg_color="transparent")
        q_row.pack(fill="x", pady=(0, 16))
        self.conv_q_lbl = ctk.CTkLabel(q_row, text="Calidad de compresión: 85%", font=FONTS["label"], text_color=COLORS["text_main"], anchor="w")
        self.conv_q_lbl.pack(fill="x", pady=(0, 6))
        self.conv_quality = ctk.CTkSlider(
            q_row, from_=60, to=95, number_of_steps=7,
            button_color=COLORS["primary"], progress_color=COLORS["primary"],
            command=lambda v: self.conv_q_lbl.configure(text=f"Calidad de compresión: {int(v)}%"),
        )
        self.conv_quality.set(85)
        self.conv_quality.pack(fill="x")

        PrimaryButton(scroll, text="Convertir y guardar imagen optimizada", command=self._handle_convert).pack(fill="x", pady=(0, 12))

        self.conv_result_card = ctk.CTkFrame(scroll, fg_color=COLORS["bg_body"], corner_radius=RADIUS["md"], border_width=1, border_color=COLORS["border"])
        self.conv_result_card.pack(fill="x")
        self.conv_result_lbl = ctk.CTkLabel(
            self.conv_result_card,
            text="El resultado de la conversión y el ahorro de espacio aparecerán aquí.",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
            wraplength=560,
            justify="left",
        )
        self.conv_result_lbl.pack(fill="x", padx=14, pady=12)

    def _pick_conv_file(self):
        path = filedialog.askopenfilename(
            title="Seleccionar imagen a convertir",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff")],
        )
        if path:
            self._conv_src_path = path
            size_kb = round(Path(path).stat().st_size / 1024, 1)
            self.conv_src_lbl.configure(text=f"{Path(path).name}  ({size_kb} KB)")

    def _handle_convert(self):
        if not self._conv_src_path:
            self.conv_result_lbl.configure(text="Selecciona primero una imagen origen.", text_color=COLORS["error"])
            return

        fmt = self.conv_fmt.get()
        ext = "jpg" if fmt == "JPEG" else fmt.lower()
        stem = Path(self._conv_src_path).stem
        out_path = filedialog.asksaveasfilename(
            title="Guardar imagen convertida",
            defaultextension=f".{ext}",
            initialfile=f"{stem}_optimizada.{ext}",
            filetypes=[(f"Imagen {fmt}", f"*.{ext}")],
        )
        if not out_path:
            return

        ok, msg, stats = ImageService.convert_image_file(
            source_path=self._conv_src_path,
            output_path=out_path,
            target_format=fmt,
            quality=int(self.conv_quality.get()),
            max_width_label=self.conv_resize.get(),
        )
        if not ok:
            self.conv_result_lbl.configure(text=msg, text_color=COLORS["error"])
            return

        detail = (
            f"{msg}\n"
            f"Resolución final: {stats.get('dimensions', '—')}  •  Guardado en: {out_path}"
        )
        self.conv_result_lbl.configure(text=detail, text_color=COLORS["success"])


class _FullscreenXRayWindow(ctk.CTkToplevel):
    """
    Visor diagnóstico a pantalla completa con herramientas médicas completas:
    Zoom (rueda o botones), pan libre (clic y arrastrar), brillo, contraste,
    negativo, rotación 90° y salida rápida con Esc.
    """

    def __init__(
        self,
        master,
        record: dict,
        zoom: float = 1.0,
        brightness: float = 1.0,
        contrast: float = 1.0,
        invert: bool = False,
        rotation: int = 0,
    ):
        super().__init__(master)
        self.record = record
        self.zoom = zoom
        self.brightness = brightness
        self.contrast = contrast
        self.invert = invert
        self.rotation = rotation
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._drag_x = 0
        self._drag_y = 0
        self._tk_photo: Optional[ImageTk.PhotoImage] = None
        self._img_id: Optional[int] = None

        self.title(f"Visor Rx Pantalla Completa — {record['patientName']}")
        self.configure(fg_color="#0b1120")

        # Pantalla completa multiplataforma (Windows / Linux)
        try:
            self.attributes("-fullscreen", True)
        except Exception:
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            self.geometry(f"{sw}x{sh}+0+0")

        self.bind("<Escape>", lambda _e: self.destroy())

        self._build_ui()
        self.lift()
        self.focus_force()
        self.after(60, self._render_image)

    def _build_ui(self):
        # Barra superior oscura de herramientas
        top = ctk.CTkFrame(self, fg_color="#1e293b", corner_radius=0, height=58)
        top.pack(fill="x")
        top.pack_propagate(False)

        inner = ctk.CTkFrame(top, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=10)

        ctk.CTkLabel(
            inner,
            text=f"{self.record['title']}  —  {self.record['patientName']}",
            font=FONTS["label"],
            text_color=COLORS["white"],
            anchor="w",
        ).pack(side="left", padx=(0, 18))

        self._dark_btn(inner, "Zoom -", lambda: self._adjust_zoom(-0.2), width=66).pack(side="left", padx=2)
        self.zoom_lbl = ctk.CTkLabel(
            inner,
            text=f"{int(self.zoom * 100)}%",
            font=FONTS["tiny_bold"],
            text_color="#93c5fd",
            width=46,
        )
        self.zoom_lbl.pack(side="left")
        self._dark_btn(inner, "Zoom +", lambda: self._adjust_zoom(0.2), width=66).pack(side="left", padx=(2, 10))

        self._dark_btn(inner, "Rotar 90°", self._rotate, width=78).pack(side="left", padx=3)
        self.inv_btn = self._dark_btn(
            inner,
            "Negativo: ON" if self.invert else "Negativo",
            self._toggle_invert,
            width=96,
            active=self.invert,
        )
        self.inv_btn.pack(side="left", padx=3)
        self._dark_btn(inner, "Restablecer", self._reset_all, width=90).pack(side="left", padx=(3, 14))

        # Brillo y Contraste inline
        ctk.CTkLabel(inner, text="Brillo", font=FONTS["tiny_bold"], text_color="#cbd5e1").pack(side="left", padx=(0, 4))
        self.b_slider = ctk.CTkSlider(
            inner, from_=0.4, to=1.8, width=110,
            button_color=COLORS["primary"], progress_color=COLORS["primary"],
            command=self._on_bright,
        )
        self.b_slider.set(self.brightness)
        self.b_slider.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(inner, text="Contraste", font=FONTS["tiny_bold"], text_color="#cbd5e1").pack(side="left", padx=(0, 4))
        self.c_slider = ctk.CTkSlider(
            inner, from_=0.4, to=2.0, width=110,
            button_color=COLORS["primary"], progress_color=COLORS["primary"],
            command=self._on_contrast,
        )
        self.c_slider.set(self.contrast)
        self.c_slider.pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            inner,
            text="Salir (Esc)",
            width=96,
            height=32,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["error"],
            hover_color="#b91c1c",
            text_color=COLORS["white"],
            font=FONTS["small_bold"],
            command=self.destroy,
        ).pack(side="right")

        # Canvas central a pantalla completa
        self.canvas = tk.Canvas(
            self,
            bg="#0b1120",
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self._on_pan_start)
        self.canvas.bind("<B1-Motion>", self._on_pan_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_pan_end)
        self.canvas.bind("<Double-Button-1>", lambda _e: self._reset_position())
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Button-4>", lambda _e: self._adjust_zoom(0.15))
        self.canvas.bind("<Button-5>", lambda _e: self._adjust_zoom(-0.15))
        self.canvas.bind("<Configure>", lambda _e: self._reposition())

        # Barra inferior con hallazgos y ayuda de controles
        bottom = ctk.CTkFrame(self, fg_color="#1e293b", corner_radius=0)
        bottom.pack(fill="x")

        ctk.CTkLabel(
            bottom,
            text=(
                f"C.I: {self.record['patientIdCard']}  |  Proveniencia: {self.record.get('patientOrigin', '—')}  |  "
                f"Fecha: {self.record['takenDate']}  |  Normal: {self.record['isNormal']}  |  "
                f"Hallazgos: {self.record.get('findings') or '—'}"
            ),
            font=FONTS["small"],
            text_color="#e2e8f0",
            anchor="w",
        ).pack(side="left", padx=16, pady=8)

        ctk.CTkLabel(
            bottom,
            text="Scroll: Zoom  •  Arrastrar: Mover  •  Doble clic: Centrar  •  Esc: Salir",
            font=FONTS["tiny_bold"],
            text_color="#94a3b8",
        ).pack(side="right", padx=16, pady=8)

    @staticmethod
    def _dark_btn(parent, text: str, command, width: int = 80, active: bool = False):
        return ctk.CTkButton(
            parent,
            text=text,
            width=width,
            height=30,
            corner_radius=RADIUS["sm"],
            fg_color=COLORS["primary"] if active else "#334155",
            hover_color=COLORS["primary_dark"] if active else "#475569",
            text_color=COLORS["white"],
            font=FONTS["tiny_bold"],
            command=command,
        )

    def _render_image(self):
        if not self.winfo_exists():
            return
        cw = max(800, self.canvas.winfo_width())
        ch = max(560, self.canvas.winfo_height())
        pil_img = ImageService.process_for_viewer(
            file_path=self.record["filePath"],
            base_max_size=(cw - 80, ch - 60),
            zoom=self.zoom,
            brightness=self.brightness,
            contrast=self.contrast,
            invert=self.invert,
            rotation=self.rotation,
        )
        self.canvas.delete("all")
        self._img_id = None
        if pil_img is None:
            return
        self._tk_photo = ImageTk.PhotoImage(pil_img)
        cx = cw / 2 + self.pan_x
        cy = ch / 2 + self.pan_y
        self._img_id = self.canvas.create_image(cx, cy, image=self._tk_photo, anchor="center")

    def _reposition(self):
        if self._img_id is None:
            return
        cx = self.canvas.winfo_width() / 2 + self.pan_x
        cy = self.canvas.winfo_height() / 2 + self.pan_y
        self.canvas.coords(self._img_id, cx, cy)

    def _on_pan_start(self, event):
        self._drag_x = event.x
        self._drag_y = event.y
        self.canvas.configure(cursor="fleur")

    def _on_pan_move(self, event):
        if self._img_id is None:
            return
        dx = event.x - self._drag_x
        dy = event.y - self._drag_y
        self._drag_x = event.x
        self._drag_y = event.y
        self.pan_x += dx
        self.pan_y += dy
        self.canvas.move(self._img_id, dx, dy)

    def _on_pan_end(self, _event=None):
        self.canvas.configure(cursor="hand2")

    def _on_wheel(self, event):
        if event.delta > 0:
            self._adjust_zoom(0.15)
        elif event.delta < 0:
            self._adjust_zoom(-0.15)

    def _adjust_zoom(self, delta: float):
        self.zoom = round(min(5.0, max(0.4, self.zoom + delta)), 2)
        self.zoom_lbl.configure(text=f"{int(self.zoom * 100)}%")
        self._render_image()

    def _rotate(self):
        self.rotation = (self.rotation + 90) % 360
        self._render_image()

    def _toggle_invert(self):
        self.invert = not self.invert
        self.inv_btn.configure(
            text="Negativo: ON" if self.invert else "Negativo",
            fg_color=COLORS["primary"] if self.invert else "#334155",
        )
        self._render_image()

    def _on_bright(self, val: float):
        self.brightness = float(val)
        self._render_image()

    def _on_contrast(self, val: float):
        self.contrast = float(val)
        self._render_image()

    def _reset_position(self):
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.zoom_lbl.configure(text="100%")
        self._render_image()

    def _reset_all(self):
        self.zoom = 1.0
        self.brightness = 1.0
        self.contrast = 1.0
        self.invert = False
        self.rotation = 0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.b_slider.set(1.0)
        self.c_slider.set(1.0)
        self.zoom_lbl.configure(text="100%")
        self.inv_btn.configure(text="Negativo", fg_color="#334155")
        self._render_image()
