"""Wo die App ihre Zugangsdaten sucht und speichert."""
import os
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)


def app_dir() -> Path:
    """Ordner der .exe (gepackt) bzw. Projektordner (beim Entwickeln)."""
    if FROZEN:
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _bundled() -> Path:
    """In die .exe eingebettete Dateien (PyInstaller entpackt sie nach _MEIPASS)."""
    return Path(getattr(sys, "_MEIPASS", app_dir()))


def _client_secret() -> Path:
    # Eine Datei neben der .exe hat Vorrang (z. B. für ein anderes Google-Projekt).
    beside = app_dir() / "client_secret.json"
    return beside if beside.exists() else _bundled() / "client_secret.json"


def _data_dir() -> Path:
    """Gepackt: %LOCALAPPDATA%\\PixelKino, damit die .exe überall liegen darf."""
    if FROZEN:
        d = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PixelKino"
        d.mkdir(parents=True, exist_ok=True)
        return d
    return app_dir()


CLIENT_SECRET = _client_secret()
DATA_DIR = _data_dir()
TOKEN = DATA_DIR / "token.json"
LIMIT_FILE = DATA_DIR / "upload_limit.json"   # wann das YouTube-Tageslimit zuletzt zugeschlagen hat
LOG_FILE = DATA_DIR / "pixelkino.log"
