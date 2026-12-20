"""Wo die App ihre Zugangsdaten sucht und speichert."""
import sys
from pathlib import Path


def app_dir() -> Path:
    """Ordner der .exe (gepackt) bzw. Projektordner (beim Entwickeln)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


CLIENT_SECRET = app_dir() / "client_secret.json"
TOKEN = app_dir() / "token.json"
