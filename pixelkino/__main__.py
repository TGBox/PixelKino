"""Kommandozeile:  python -m pixelkino "C:\\Pfad\\zum\\Videoordner" """
import sys
from pathlib import Path

from . import batch


def main() -> int:
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        print('Aufruf: python -m pixelkino "C:\\Pfad\\zum\\Videoordner"')
        return 2
    ev = batch.Events(
        on_start=lambda i, n, v: print(f"[{i}/{n}] {v.name}"),
        on_progress=lambda f: print(f"   {int(f * 100):3d} %", end="\r"),
        on_done=lambda v, url, skipped: print(f"   {'schon hochgeladen' if skipped else 'fertig'}: {url}"),
        on_error=lambda v, e: print(f"   FEHLER: {e}"),
    )
    res = batch.run(Path(sys.argv[1]), ev)
    print(f"\n{len(res.done)} QR-Codes in {res.out_dir}")
    if res.failed:
        print(f"{len(res.failed)} Videos fehlgeschlagen, einfach nochmal starten.")
    if res.quota_hit:
        print("YouTube-Tageslimit erreicht. Morgen nochmal starten, es geht dort weiter.")
    return 1 if (res.failed or res.quota_hit) else 0


if __name__ == "__main__":
    sys.exit(main())
