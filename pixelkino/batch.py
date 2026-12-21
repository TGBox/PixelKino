"""Lädt alle Videos eines Ordners hoch und erzeugt pro Video einen QR-Code.

Welche Videos schon hochgeladen sind, steht in <Videoordner>/.pixelkino.json.
So macht ein abgebrochener Lauf beim nächsten Start dort weiter, egal wohin
die QR-Codes gespeichert werden.
"""
import csv
import json
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

from . import limit
from .log import log
from .qr import make_qr
from .youtube import QuotaExceeded, Uploader

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".wmv", ".mts", ".m2ts",
              ".3gp", ".webm", ".mpg", ".mpeg"}
OUT_DIR_NAME = "PixelKino_QR"
STATE_NAME = ".pixelkino.json"


def find_videos(folder: Path) -> List[Path]:
    return sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS),
                  key=lambda p: p.name.lower())


def video_url(video_id: str) -> str:
    return f"https://youtu.be/{video_id}"


@dataclass
class Events:
    """Rückmeldungen an CLI oder Oberfläche."""
    on_start: Callable[[int, int, Path], None] = lambda i, n, v: None      # Video i von n beginnt
    on_progress: Callable[[float], None] = lambda f: None                   # 0.0 .. 1.0
    on_done: Callable[[Path, str, bool], None] = lambda v, url, skipped: None
    on_error: Callable[[Path, Exception], None] = lambda v, e: None


@dataclass
class Result:
    out_dir: Path
    done: List[Path] = field(default_factory=list)
    failed: List[Path] = field(default_factory=list)
    quota_hit: bool = False
    free_at: Optional[datetime] = None   # voraussichtlich wieder frei


def _load_state(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save_state(path: Path, state: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _write_csv(out_dir: Path, videos: List[Path], state: dict) -> None:
    with open(out_dir / "links.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Datei", "Link", "QR-Code"])
        for v in videos:
            if v.name in state:
                w.writerow([v.name, video_url(state[v.name]), f"{v.stem}.png"])


def default_out_dir(folder: Path) -> Path:
    return Path(folder) / OUT_DIR_NAME


def run(folder: Path, events: Optional[Events] = None,
        uploader_factory: Callable[[], Uploader] = Uploader,
        out_dir: Optional[Path] = None) -> Result:
    events = events or Events()
    folder = Path(folder)
    out_dir = Path(out_dir) if out_dir else default_out_dir(folder)
    out_dir.mkdir(parents=True, exist_ok=True)
    state_file = folder / STATE_NAME
    legacy = default_out_dir(folder) / "upload_state.json"   # Speicherort bis Version 0.1
    state = _load_state(legacy)
    state.update(_load_state(state_file))    # Dateiname -> YouTube-ID
    if legacy.exists():
        _save_state(state_file, state)
        legacy.unlink()
    videos = find_videos(folder)
    result = Result(out_dir)
    uploader = None

    for i, video in enumerate(videos, 1):
        events.on_start(i, len(videos), video)
        try:
            if video.name in state:
                skipped = True
            else:
                uploader = uploader or uploader_factory()
                state[video.name] = uploader.upload(video, video.stem, events.on_progress)
                _save_state(state_file, state)
                limit.clear()
                log.info("Hochgeladen: %s -> %s", video.name, state[video.name])
                skipped = False
            url = video_url(state[video.name])
            make_qr(url, out_dir / f"{video.stem}.png")
            result.done.append(video)
            events.on_done(video, url, skipped)
        except QuotaExceeded as err:
            result.quota_hit = True
            result.free_at = limit.record(str(err))
            events.on_error(video, Exception(
                f"YouTube-Tageslimit erreicht, voraussichtlich wieder frei {limit.describe(result.free_at)}. "
                "Der Rest wird beim nächsten Start hochgeladen."))
            break
        except Exception as err:  # ein kaputtes Video soll den Rest nicht aufhalten
            log.error("Fehler bei %s: %s", video.name, err)
            result.failed.append(video)
            events.on_error(video, err)

    _write_csv(out_dir, videos, state)
    return result
