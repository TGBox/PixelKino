"""Einfaches Logbuch in pixelkino.log (gepackt unter %LOCALAPPDATA%\\PixelKino)."""
import logging
from logging.handlers import RotatingFileHandler

from .paths import LOG_FILE

log = logging.getLogger("pixelkino")
if not log.handlers:
    try:
        _h = RotatingFileHandler(LOG_FILE, maxBytes=500_000, backupCount=1, encoding="utf-8")
        _h.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S"))
        log.addHandler(_h)
    except OSError:
        log.addHandler(logging.NullHandler())
    log.setLevel(logging.INFO)
