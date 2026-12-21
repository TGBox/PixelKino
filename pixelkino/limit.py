"""Merkt sich, wann YouTube das tägliche Upload-Limit gemeldet hat.

YouTube nennt keinen Zeitpunkt, ab dem es weitergeht. Erfahrungsgemäß ist das
Limit etwa 24 Stunden nach dem ersten Treffer wieder frei. Trifft man es in
dieser Zeit erneut, bleibt der erste Zeitpunkt maßgeblich.
"""
import json
from datetime import datetime, timedelta
from typing import Optional

from .log import log
from .paths import LIMIT_FILE

WINDOW = timedelta(hours=24)


def _now() -> datetime:
    return datetime.now().astimezone()


def hit_at() -> Optional[datetime]:
    try:
        return datetime.fromisoformat(json.loads(LIMIT_FILE.read_text(encoding="utf-8"))["hit_at"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def free_at() -> Optional[datetime]:
    """Voraussichtliches Ende der Sperre, oder None, wenn keine (mehr) besteht."""
    t = hit_at()
    if t is None or _now() >= t + WINDOW:
        return None
    return t + WINDOW


def record(reason: str = "") -> datetime:
    """Limit-Treffer speichern und das voraussichtliche Ende zurückgeben."""
    first = hit_at() if free_at() else None
    if first is None:
        first = _now()
        LIMIT_FILE.write_text(json.dumps({"hit_at": first.isoformat(timespec="seconds"),
                                          "reason": reason}, indent=2), encoding="utf-8")
    end = first + WINDOW
    log.warning("YouTube-Upload-Limit erreicht (%s). Erster Treffer %s, voraussichtlich frei ab %s.",
                reason or "?", first.strftime("%d.%m. %H:%M"), end.strftime("%d.%m. %H:%M"))
    return end


def clear() -> None:
    """Nach einem erfolgreichen Upload ist das Limit offensichtlich wieder frei."""
    if LIMIT_FILE.exists():
        LIMIT_FILE.unlink()
        log.info("Upload wieder möglich, Limit-Vermerk entfernt.")


def describe(end: datetime) -> str:
    """z. B. 'heute um 13:05', 'morgen um 09:10' oder 'am 24.12. um 13:05'."""
    days = (end.date() - _now().date()).days
    day = {0: "heute", 1: "morgen"}.get(days, f"am {end:%d.%m.}")
    return f"{day} um {end:%H:%M} Uhr"
