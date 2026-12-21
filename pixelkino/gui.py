"""Windows-Oberfläche (Tkinter): Ordner wählen, Start, Fortschritt, Ergebnis öffnen."""
import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __version__, batch, limit
from .paths import CLIENT_SECRET


def _resource(rel: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"PixelKino {__version__}")
        self.geometry("660x500")
        self.minsize(520, 380)
        try:
            self.iconbitmap(str(_resource("assets/PixelKino.ico")))
        except tk.TclError:
            pass

        self.events: "queue.Queue[tuple]" = queue.Queue()
        self.folder = tk.StringVar()
        self.target = tk.StringVar()
        self._auto_target = ""
        self.status = tk.StringVar(value="Wähle den Ordner mit den Videos für dein Fotobuch.")
        self.out_dir = None
        self._build()
        self._limit_tick()
        self.after(100, self._poll)

    # ---------- Aufbau ----------
    def _build(self):
        pad = {"padx": 12, "pady": 6}
        top = ttk.Frame(self)
        top.pack(fill="x", **pad)
        ttk.Label(top, text="Videoordner:").pack(side="left")
        ttk.Entry(top, textvariable=self.folder).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(top, text="Auswählen …", command=self._choose).pack(side="left")

        row = ttk.Frame(self)
        row.pack(fill="x", **pad)
        ttk.Label(row, text="QR-Codes nach:").pack(side="left")
        ttk.Entry(row, textvariable=self.target).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(row, text="Auswählen …", command=self._choose_target).pack(side="left")

        btns = ttk.Frame(self)
        btns.pack(fill="x", **pad)
        self.start_btn = ttk.Button(btns, text="Hochladen und QR-Codes erstellen", command=self._start)
        self.start_btn.pack(side="left")
        self.open_btn = ttk.Button(btns, text="QR-Ordner öffnen", command=self._open_out, state="disabled")
        self.open_btn.pack(side="right")

        # Hinweis auf das YouTube-Tageslimit, nur sichtbar solange es gilt
        self.limit_text = tk.StringVar()
        self.limit_label = tk.Label(self, textvariable=self.limit_text, bg="#fde7c4", fg="#7a3e00",
                                    anchor="w", justify="left", padx=10, pady=6)
        self._status_label = ttk.Label(self, textvariable=self.status)
        self._status_label.pack(fill="x", **pad)
        ttk.Label(self, text="Aktuelles Video").pack(anchor="w", padx=12)
        self.bar_video = ttk.Progressbar(self, maximum=1.0)
        self.bar_video.pack(fill="x", padx=12, pady=(0, 6))
        ttk.Label(self, text="Gesamt").pack(anchor="w", padx=12)
        self.bar_total = ttk.Progressbar(self)
        self.bar_total.pack(fill="x", padx=12, pady=(0, 6))

        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True, **pad)
        self.log = tk.Text(frame, height=10, state="disabled", wrap="none")
        sb = ttk.Scrollbar(frame, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        self.log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    # ---------- Upload-Limit ----------
    def _refresh_limit(self):
        end = limit.free_at()
        if end:
            hit = limit.hit_at()
            self.limit_text.set(
                f"⏳ YouTube-Tageslimit erreicht am {hit:%d.%m. um %H:%M} Uhr.\n"
                f"Uploads voraussichtlich wieder möglich {limit.describe(end)}.")
            if not self.limit_label.winfo_manager():
                self.limit_label.pack(fill="x", padx=12, pady=(6, 0), before=self._status_label)
        elif self.limit_label.winfo_manager():
            self.limit_label.pack_forget()

    def _limit_tick(self):
        self._refresh_limit()
        self.after(60_000, self._limit_tick)

    # ---------- Aktionen ----------
    def _choose(self):
        d = filedialog.askdirectory(title="Ordner mit den Videos wählen")
        if d:
            self.folder.set(d)
            # Zielordner mitziehen, solange der Nutzer keinen eigenen gewählt hat
            if self.target.get().strip() in ("", self._auto_target):
                self._auto_target = str(batch.default_out_dir(Path(d)))
                self.target.set(self._auto_target)
            n = len(batch.find_videos(Path(d)))
            self.status.set(f"{n} Videos gefunden.")

    def _choose_target(self):
        d = filedialog.askdirectory(title="Wohin sollen die QR-Codes?")
        if d:
            self.target.set(d)

    def _start(self):
        folder = Path(self.folder.get().strip())
        if not folder.is_dir():
            messagebox.showwarning("PixelKino", "Bitte zuerst einen gültigen Videoordner wählen.")
            return
        if not batch.find_videos(folder):
            messagebox.showwarning("PixelKino", "In diesem Ordner sind keine Videos.")
            return
        if not CLIENT_SECRET.exists():
            messagebox.showerror("PixelKino", f"client_secret.json fehlt.\nLege sie hierhin:\n{CLIENT_SECRET.parent}")
            return
        end = limit.free_at()
        if end and not messagebox.askyesno(
                "PixelKino",
                f"Das YouTube-Tageslimit ist voraussichtlich erst {limit.describe(end)} wieder frei.\n\n"
                "Schon hochgeladene Videos bekommen trotzdem ihre QR-Codes, neue Uploads "
                "schlagen vermutlich fehl.\n\nTrotzdem jetzt starten?"):
            return
        target = self.target.get().strip()
        out_dir = Path(target) if target else batch.default_out_dir(folder)
        self.start_btn.configure(state="disabled")
        self.open_btn.configure(state="disabled")
        self._clear_log()
        self.status.set("Anmeldung bei Google … (ggf. im Browser bestätigen)")
        threading.Thread(target=self._worker, args=(folder, out_dir), daemon=True).start()

    def _worker(self, folder: Path, out_dir: Path):
        q = self.events
        ev = batch.Events(
            on_start=lambda i, n, v: q.put(("start", i, n, v.name)),
            on_progress=lambda f: q.put(("progress", f)),
            on_done=lambda v, url, skipped: q.put(("done", v.name, url, skipped)),
            on_error=lambda v, e: q.put(("error", v.name, str(e))),
        )
        try:
            q.put(("finished", batch.run(folder, ev, out_dir=out_dir)))
        except Exception as e:
            q.put(("fatal", str(e)))

    def _open_out(self):
        if self.out_dir:
            os.startfile(self.out_dir)  # Windows

    # ---------- Ereignisse aus dem Upload-Thread ----------
    def _poll(self):
        try:
            while True:
                self._handle(self.events.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _handle(self, msg):
        kind = msg[0]
        if kind == "start":
            _, i, n, name = msg
            self.bar_total.configure(maximum=n, value=i - 1)
            self.bar_video.configure(value=0)
            self.status.set(f"Video {i} von {n}: {name}")
        elif kind == "progress":
            self.bar_video.configure(value=msg[1])
        elif kind == "done":
            _, name, url, skipped = msg
            self.bar_total.step(1)
            self._write(f"✔ {name}  →  {url}{'  (war schon hochgeladen)' if skipped else ''}")
        elif kind == "error":
            self._write(f"✘ {msg[1]}: {msg[2]}")
        elif kind == "fatal":
            self._finish()
            self.status.set("Abgebrochen.")
            messagebox.showerror("PixelKino", msg[1])
        elif kind == "finished":
            res = msg[1]
            self.out_dir = res.out_dir
            self._finish()
            self.open_btn.configure(state="normal")
            text = f"Fertig: {len(res.done)} QR-Codes erstellt."
            if res.failed:
                text += f" {len(res.failed)} fehlgeschlagen, einfach nochmal starten."
            if res.quota_hit:
                text = (f"YouTube-Tageslimit erreicht ({len(res.done)} fertig). Voraussichtlich wieder frei "
                        f"{limit.describe(res.free_at)}, dann nochmal starten, es geht dort weiter.")
            self.status.set(text)
            self._refresh_limit()
            if res.quota_hit or res.failed:
                messagebox.showinfo("PixelKino", text)
            else:
                self._open_out()

    def _finish(self):
        self.start_btn.configure(state="normal")

    def _write(self, line: str):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
