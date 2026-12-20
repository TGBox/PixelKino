"""Druckfähige QR-Codes."""
from pathlib import Path

import qrcode
from qrcode.constants import ERROR_CORRECT_M


def make_qr(url: str, target: Path, box_size: int = 40, border: int = 4) -> Path:
    """Schreibt einen QR-Code als PNG (300 dpi, gut über 1000 px breit)."""
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_M, box_size=box_size, border=border)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    target.parent.mkdir(parents=True, exist_ok=True)
    img.save(target, dpi=(300, 300))
    return target
