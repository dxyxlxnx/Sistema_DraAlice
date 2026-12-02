# config/settings.py
from pathlib import Path

# Rutas absolutas del proyecto (independientes del directorio de ejecución y del SO)
BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
STORAGE_DIR = BASE_DIR / "storage"
RX_STORAGE_DIR = STORAGE_DIR / "rx_images"

# Configuración general de la ventana
APP_TITLE = "Sistema del Consultorio — Dra. Alice"
WINDOW_SIZE = "1080x680"
WINDOW_MIN_WIDTH = 900
WINDOW_MIN_HEIGHT = 600
APPEARANCE_MODE = "light"
