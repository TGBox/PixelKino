"""Anmeldung bei Google und Upload eines Videos als 'nicht gelistet'."""
import random
import time
from pathlib import Path
from typing import Callable, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from .log import log
from .paths import CLIENT_SECRET, TOKEN

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
RETRY_STATUS = {500, 502, 503, 504}
QUOTA_REASONS = {"quotaExceeded", "uploadLimitExceeded", "dailyLimitExceeded", "rateLimitExceeded"}


class QuotaExceeded(Exception):
    """YouTube erlaubt heute keine weiteren Uploads."""


def _save(creds: Credentials) -> None:
    TOKEN.write_text(creds.to_json(), encoding="utf-8")


def get_credentials() -> Credentials:
    """Gespeicherte Anmeldung nutzen und still erneuern, nur notfalls im Browser anmelden."""
    if not CLIENT_SECRET.exists():
        raise FileNotFoundError(f"client_secret.json fehlt in {CLIENT_SECRET.parent}")
    creds = None
    if TOKEN.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
        except (ValueError, OSError) as err:
            log.warning("Gespeicherte Anmeldung unlesbar (%s), neu anmelden.", err)
    if creds and creds.valid:
        return creds
    if creds and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save(creds)
            log.info("Anmeldung still erneuert.")
            return creds
        except Exception as err:  # z. B. invalid_grant: im Testmodus nach 7 Tagen abgelaufen
            log.warning("Anmeldung konnte nicht erneuert werden (%s), neu anmelden.", err)
    elif creds:
        log.warning("Gespeicherte Anmeldung ohne Refresh-Token, neu anmelden.")
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
    # prompt=consent sorgt dafür, dass Google immer einen Refresh-Token mitschickt.
    # Ohne ihn liefert Google bei einer erneuten Freigabe keinen, und die Anmeldung
    # hält nur eine Stunde.
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    _save(creds)
    log.info("Neu angemeldet (Refresh-Token %s).", "vorhanden" if creds.refresh_token else "FEHLT")
    return creds


def _reason(err: HttpError) -> str:
    try:
        return err.error_details[0].get("reason", "")
    except Exception:
        return ""


class Uploader:
    def __init__(self):
        self._yt = build("youtube", "v3", credentials=get_credentials())

    def upload(self, video: Path, title: str,
               on_progress: Optional[Callable[[float], None]] = None) -> str:
        """Lädt ein Video hoch und gibt die YouTube-ID zurück."""
        body = {
            "snippet": {"title": title[:100], "categoryId": "22"},
            "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False},
        }
        media = MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True)
        request = self._yt.videos().insert(part="snippet,status", body=body, media_body=media)
        response, tries = None, 0
        while response is None:
            try:
                status, response = request.next_chunk()
                tries = 0
                if status and on_progress:
                    on_progress(status.progress())
            except HttpError as err:
                if _reason(err) in QUOTA_REASONS:  # kommt je nach Limit als 400 oder 403
                    raise QuotaExceeded(_reason(err)) from err
                if err.resp.status not in RETRY_STATUS or tries >= 5:
                    raise
                tries += 1
                time.sleep(2 ** tries + random.random())
            except (ConnectionError, TimeoutError, OSError):
                if tries >= 5:
                    raise
                tries += 1
                time.sleep(2 ** tries + random.random())
        if on_progress:
            on_progress(1.0)
        return response["id"]
