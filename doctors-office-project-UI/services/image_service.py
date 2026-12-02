# services/image_service.py
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Optional
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from config.settings import RX_STORAGE_DIR


SUPPORTED_OUTPUT_FORMATS = ["WEBP", "JPEG", "PNG"]
RESIZE_OPTIONS = ["Original", "1920 px", "1280 px", "800 px"]


class ImageService:
    """
    Servicio para el Módulo Visor de Imágenes Médicas y Convertidor de Formatos:
    - Almacena los archivos de imagen en disco (storage/rx_images/<cedula>/...)
      y mantiene únicamente metadatos ligeros en memoria (listo para tabla MedImg en SQLite).
    - Convierte imágenes a formatos ligeros (WEBP / JPEG / PNG) para reducir almacenamiento.
    - Aplica ajustes visuales en tiempo real (brillo, contraste, negativo, rotación, zoom).
    """

    _records: list[dict] = []
    _initialized: bool = False

    @classmethod
    def _generate_demo_rx(cls, dest_path: Path, variant: str = "normal") -> None:
        """Crea una placa demostrativa de Rx de tórax estilizada para pruebas en expoferia."""
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        w, h = 640, 640
        img = Image.new("L", (w, h), 14)
        d = ImageDraw.Draw(img)

        # Silueta torácica suave
        d.ellipse([95, 70, 545, 595], fill=42)
        # Campos pulmonares (izquierdo y derecho)
        d.ellipse([135, 120, 305, 485], fill=125)
        d.ellipse([335, 120, 505, 485], fill=125)
        # Mediastino y columna vertebral central
        d.rounded_rectangle([292, 95, 348, 520], radius=16, fill=205)
        # Silueta cardíaca hacia la izquierda anatómica (derecha en pantalla)
        d.ellipse([305, 290, 425, 465], fill=185)
        # Arcos costales sutiles
        for y in range(155, 445, 36):
            d.arc([120, y - 22, 315, y + 36], start=190, end=350, fill=165, width=6)
            d.arc([325, y - 22, 520, y + 36], start=190, end=350, fill=165, width=6)
        # Cúpulas diafragmáticas
        d.arc([125, 430, 320, 540], start=180, end=360, fill=215, width=10)
        d.arc([320, 445, 515, 550], start=180, end=360, fill=215, width=10)

        if variant == "opacity":
            # Opacidad basal derecha simulada (NAC)
            d.ellipse([160, 355, 275, 455], fill=210)
        elif variant == "epoc":
            # Hiperinsuflación con diafragmas más planos
            d.ellipse([130, 115, 308, 505], fill=92)
            d.ellipse([332, 115, 510, 505], fill=92)
            d.line([(135, 485), (305, 490)], fill=205, width=8)
            d.line([(335, 490), (505, 485)], fill=205, width=8)

        img = img.filter(ImageFilter.GaussianBlur(radius=4))
        img = img.convert("RGB")
        img.save(dest_path, format="WEBP", quality=88)

    @classmethod
    def _ensure_demo_data(cls):
        if cls._initialized:
            return
        cls._initialized = True

        demo_specs = [
            {
                "id": 1,
                "patientId": 1,
                "patientName": "MARÍA FERNANDA GÓMEZ",
                "patientIdCard": "15482910",
                "patientOrigin": "SAN CRISTÓBAL",
                "title": "RX DE TÓRAX PA — CONTROL ASMA",
                "takenDate": "09/10/2026",
                "isNormal": "SI",
                "findings": "CAMPOS PULMONARES SIN CONSOLIDACIONES NI DERRAMES.",
                "filename": "demo_rx_maria_normal.webp",
                "variant": "normal",
            },
            {
                "id": 2,
                "patientId": 4,
                "patientName": "ROBERTO ENRIQUE MÉNDEZ",
                "patientIdCard": "10945218",
                "patientOrigin": "CORDERO",
                "title": "RX DE TÓRAX PA — INGRESO NAC",
                "takenDate": "05/11/2026",
                "isNormal": "NO",
                "findings": "OPACIDAD ALVEOLAR EN BASE DERECHA COMPATIBLE CON NEUMONÍA.",
                "filename": "demo_rx_roberto_nac.webp",
                "variant": "opacity",
            },
            {
                "id": 3,
                "patientId": 2,
                "patientName": "CARLOS ALBERTO RAMÍREZ",
                "patientIdCard": "12890451",
                "patientOrigin": "RUBIO",
                "title": "RX DE TÓRAX PA — SEGUIMIENTO EPOC",
                "takenDate": "26/11/2026",
                "isNormal": "NO",
                "findings": "HIPERINSUFLACIÓN PULMONAR Y APLANAMIENTO DIAFRAGMÁTICO.",
                "filename": "demo_rx_carlos_epoc.webp",
                "variant": "epoc",
            },
        ]

        cls._records = []
        for spec in demo_specs:
            path = RX_STORAGE_DIR / spec["patientIdCard"] / spec["filename"]
            if not path.exists():
                cls._generate_demo_rx(path, variant=spec["variant"])

            size_kb = round(path.stat().st_size / 1024, 1)
            with Image.open(path) as im:
                dims = f"{im.width}x{im.height}"

            cls._records.append(
                {
                    "id": spec["id"],
                    "patientId": spec["patientId"],
                    "patientName": spec["patientName"],
                    "patientIdCard": spec["patientIdCard"],
                    "patientOrigin": spec["patientOrigin"],
                    "title": spec["title"],
                    "takenDate": spec["takenDate"],
                    "isNormal": spec["isNormal"],
                    "findings": spec["findings"],
                    "filePath": str(path),
                    "format": "WEBP",
                    "sizeKb": size_kb,
                    "dimensions": dims,
                }
            )

    @classmethod
    def list_images(cls, patient_id: Optional[int] = None) -> list[dict]:
        cls._ensure_demo_data()
        if patient_id is None:
            return [deepcopy(r) for r in cls._records]
        return [deepcopy(r) for r in cls._records if r["patientId"] == patient_id]

    @classmethod
    def get_by_id(cls, img_id: int) -> Optional[dict]:
        cls._ensure_demo_data()
        for r in cls._records:
            if r["id"] == img_id:
                return deepcopy(r)
        return None

    @classmethod
    def import_rx_image(
        cls,
        source_path: str,
        patient: dict,
        title: str,
        taken_date: str,
        is_normal: str,
        findings: str,
        target_format: str = "WEBP",
        quality: int = 85,
    ) -> tuple[bool, str, Optional[dict]]:
        """Importa una placa local, la optimiza en disco y guarda solo sus metadatos."""
        cls._ensure_demo_data()
        src = Path(source_path)
        if not src.exists():
            return False, "El archivo de imagen seleccionado no existe.", None

        fmt = target_format.strip().upper()
        if fmt not in SUPPORTED_OUTPUT_FORMATS:
            fmt = "WEBP"

        ext = "jpg" if fmt == "JPEG" else fmt.lower()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_dir = RX_STORAGE_DIR / patient["idCard"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / f"rx_{stamp}.{ext}"

        try:
            orig_kb = max(0.1, src.stat().st_size / 1024)
            with Image.open(src) as im:
                rgb = im.convert("RGB")
                save_kwargs = {"quality": quality} if fmt in ("WEBP", "JPEG") else {"optimize": True}
                rgb.save(dest_path, format=fmt, **save_kwargs)
                dims = f"{rgb.width}x{rgb.height}"
        except Exception as exc:
            return False, f"No se pudo procesar la imagen: {exc}", None

        new_kb = round(dest_path.stat().st_size / 1024, 1)
        saved_pct = round(max(0.0, (1 - (new_kb / orig_kb)) * 100), 1)

        new_id = max((r["id"] for r in cls._records), default=0) + 1
        record = {
            "id": new_id,
            "patientId": patient["id"],
            "patientName": patient["name"],
            "patientIdCard": patient["idCard"],
            "patientOrigin": patient.get("origin", "NO ESPECIFICADA"),
            "title": (title.strip() or f"RX DE TÓRAX — {patient['name']}").upper(),
            "takenDate": taken_date.strip() or datetime.now().strftime("%d/%m/%Y"),
            "isNormal": is_normal.strip().upper() or "NO ESPECIFICADO",
            "findings": (findings.strip() or "SIN HALLAZGOS REGISTRADOS").upper(),
            "filePath": str(dest_path),
            "format": fmt,
            "sizeKb": new_kb,
            "dimensions": dims,
        }
        cls._records.insert(0, record)
        msg = f"Placa importada en {fmt} ({new_kb} KB" + (
            f", {saved_pct}% más ligera)." if saved_pct > 0 else ")."
        )
        return True, msg, deepcopy(record)

    @classmethod
    def convert_image_file(
        cls,
        source_path: str,
        output_path: str,
        target_format: str = "WEBP",
        quality: int = 85,
        max_width_label: str = "Original",
    ) -> tuple[bool, str, dict]:
        """Convierte y optimiza cualquier imagen médica a WEBP, JPEG o PNG."""
        src = Path(source_path)
        if not src.exists():
            return False, "La imagen origen no existe.", {}

        fmt = target_format.strip().upper()
        if fmt not in SUPPORTED_OUTPUT_FORMATS:
            return False, "Formato de salida no soportado.", {}

        max_w = None
        if max_width_label and max_width_label != "Original":
            try:
                max_w = int(max_width_label.split()[0])
            except ValueError:
                max_w = None

        try:
            orig_kb = round(src.stat().st_size / 1024, 1)
            with Image.open(src) as im:
                out_img = im.convert("RGB")
                if max_w and out_img.width > max_w:
                    ratio = max_w / out_img.width
                    new_h = max(1, int(out_img.height * ratio))
                    out_img = out_img.resize((max_w, new_h), Image.Resampling.LANCZOS)

                save_kwargs = {"quality": quality} if fmt in ("WEBP", "JPEG") else {"optimize": True}
                out_img.save(output_path, format=fmt, **save_kwargs)
                dims = f"{out_img.width}x{out_img.height}"

            new_kb = round(Path(output_path).stat().st_size / 1024, 1)
            saved_pct = round(((orig_kb - new_kb) / orig_kb) * 100, 1) if orig_kb > 0 else 0.0
            stats = {
                "origKb": orig_kb,
                "newKb": new_kb,
                "savedPct": saved_pct,
                "dimensions": dims,
                "format": fmt,
            }
            return (
                True,
                f"Convertido a {fmt}: {orig_kb} KB → {new_kb} KB ({saved_pct:+.1f}% ahorro).",
                stats,
            )
        except Exception as exc:
            return False, f"Error al convertir imagen: {exc}", {}

    @staticmethod
    def process_for_viewer(
        file_path: str,
        base_max_size: tuple[int, int] = (540, 400),
        zoom: float = 1.0,
        brightness: float = 1.0,
        contrast: float = 1.0,
        invert: bool = False,
        rotation: int = 0,
    ) -> Optional[Image.Image]:
        """Aplica transformaciones diagnósticas no destructivas para mostrar en el visor."""
        path = Path(file_path)
        if not path.exists():
            return None

        with Image.open(path) as im:
            img = im.convert("RGB")
            if rotation % 360 != 0:
                img = img.rotate(-rotation, expand=True)
            if invert:
                img = ImageOps.invert(img)
            if abs(brightness - 1.0) > 0.01:
                img = ImageEnhance.Brightness(img).enhance(brightness)
            if abs(contrast - 1.0) > 0.01:
                img = ImageEnhance.Contrast(img).enhance(contrast)

            max_w, max_h = base_max_size
            scale = min(max_w / img.width, max_h / img.height) * zoom
            new_w = max(40, int(img.width * scale))
            new_h = max(40, int(img.height * scale))
            return img.resize((new_w, new_h), Image.Resampling.LANCZOS)
