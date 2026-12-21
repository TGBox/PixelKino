"""Kommandozeile:  python -m pixelkino "C:\\Videoordner" ["C:\\Zielordner für QR-Codes"]"""
import sys
from pathlib import Path

from . import batch


def main() -> int:
    if len(sys.argv) not in (2, 3) or not Path(sys.argv[1]).is_dir():
        print('Aufruf: python -m pixelkino "C:\\Videoordner" ["C:\\Zielordner für QR-Codes"]')
        return 2
    ev = batch.Events(
        on_start=lambda i, n, v: print(f"[{i}/{n}] {v.name}"),
        on_progress=lambda f: print(f"   {int(f * 100):3d} %", end="\r"),
        on_done=lambda v, url, skipped: print(f"   {'schon hochgeladen' if skipped else 'fertig'}: {url}"),
        on_error=lambda v, e: print(f"   FEHLER: {e}"),
    )
    res = batch.run(Path(sys.argv[1]), ev, out_dir=Path(sys.argv[2]) if len(sys.argv) == 3 else None)
    print(f"\n{len(res.done)} QR-Codes in {res.out_dir}")
    if res.failed:
        print(f"{len(res.failed)} Videos fehlgeschlagen, einfach nochmal starten.")
    if res.quota_hit:
        print(f"YouTube-Tageslimit erreicht. Voraussichtlich wieder frei {batch.limit.describe(res.free_at)}, "
              "dann nochmal starten, es geht dort weiter.")
    return 1 if (res.failed or res.quota_hit) else 0


if __name__ == "__main__":
    sys.exit(main())
