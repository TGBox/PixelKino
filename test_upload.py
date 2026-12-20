"""Schritt 1: Testet den YouTube-Zugang mit dem Upload eines einzelnen Videos.

Aufruf:  python test_upload.py "C:\\Pfad\\zum\\video.mp4"

Benötigt client_secret.json im selben Ordner. Beim ersten Start öffnet sich
der Browser für die Google-Anmeldung; danach wird token.json gespeichert.
"""
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
HERE = Path(__file__).resolve().parent
CLIENT_SECRET = HERE / "client_secret.json"
TOKEN = HERE / "token.json"


def get_credentials() -> Credentials:
    creds = Credentials.from_authorized_user_file(TOKEN, SCOPES) if TOKEN.exists() else None
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            TOKEN.write_text(creds.to_json())
            return creds
        except Exception:
            pass  # Token abgelaufen (im Testmodus nach 7 Tagen): neu anmelden
    flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET, SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN.write_text(creds.to_json())
    return creds


def upload(video: Path) -> str:
    youtube = build("youtube", "v3", credentials=get_credentials())
    body = {
        "snippet": {"title": video.stem, "categoryId": "22"},
        "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  {int(status.progress() * 100)} %")
    print("Sichtbarkeit laut YouTube:", response["status"]["privacyStatus"])
    return f"https://youtu.be/{response['id']}"


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit('Aufruf: python test_upload.py "C:\\Pfad\\zum\\video.mp4"')
    print("Fertig:", upload(Path(sys.argv[1])))
