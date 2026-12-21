# PixelKino

Windows-App, die lokale Videos als **nicht gelistete** YouTube-Videos hochlädt
und für jedes Video einen druckfähigen QR-Code erzeugt, zum Einfügen in Fotobücher.

## Plan

1. **YouTube-Zugang einrichten und testen**: Google-Cloud-Projekt mit YouTube Data API v3,
   OAuth-Zugang für den eigenen Kanal, Testupload eines einzelnen Videos.
2. **Kernfunktion**: alle Videos eines Ordners hochladen (nicht gelistet), pro Video ein
   hochauflösender QR-Code (PNG, gleicher Dateiname) plus Linkliste (CSV); Fortsetzen nach Abbruch.
3. **Windows-Oberfläche**: Ordner wählen, Start, Fortschritt, Ausgabeordner öffnen;
   ausgeliefert als einzelne .exe (PyInstaller).
4. **Praxistest mit einem echten Fotobuch** und Feinschliff (QR-Größe, Rand, Beschriftung).

## Bekannte Einschränkungen der YouTube-API

- Uploads aus einem **ungeprüften** API-Projekt werden von YouTube auf *privat* gesperrt.
  Abhilfe: kostenloses Audit bei Google beantragen oder die Videos nach dem Upload in
  YouTube Studio per Sammelbearbeitung auf *nicht gelistet* stellen.
- Das tägliche API-Kontingent begrenzt die Zahl der Uploads pro Tag.

Siehe https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits

## Benutzung (Kommandozeile, bis die Oberfläche fertig ist)

```
python -m pip install -r requirements.txt
python -m pixelkino "C:\Pfad\zum\Videoordner"
```

Optional als zweites Argument ein Zielordner für die QR-Codes (Standard: Unterordner `PixelKino_QR`
des Videoordners). Ergebnis: ein QR-Code (PNG, 300 dpi) pro Video mit gleichem Dateinamen und
`links.csv` mit allen Links. Welche Videos schon hochgeladen sind, merkt sich `.pixelkino.json` im Videoordner. Ein abgebrochener
Lauf (z. B. YouTube-Tageslimit) macht beim nächsten Start dort weiter und lädt nichts doppelt hoch.

## Oberfläche und .exe

- Starten beim Entwickeln: `python PixelKino.pyw`
- .exe bauen: `build.bat` ausführen. Ergebnis: `dist\PixelKino.exe`, eine einzelne Datei mit eingebetteter
  `client_secret.json`. Die Anmeldung (`token.json`) speichert die .exe unter `%LOCALAPPDATA%\PixelKino`.
  Dort liegen auch `pixelkino.log` (Logbuch: Uploads, Anmeldung, Fehler) und `upload_limit.json`.
- YouTube-Tageslimit: Beim ersten Treffer merkt sich die App den Zeitpunkt in `upload_limit.json` und
  zeigt bis etwa 24 Stunden danach einen Hinweis mit der voraussichtlichen Freigabe an. Nach dem nächsten
  erfolgreichen Upload verschwindet der Vermerk.
- Anmeldung: Die App fordert bei der Browser-Anmeldung immer einen Refresh-Token an (`prompt=consent`),
  damit sie sich danach still erneuern kann. Solange das Google-Projekt im Status *Testing* ist, läuft
  dieser trotzdem nach 7 Tagen ab.
- Die .exe nicht weitergeben: Wer sie hat, kann die eingebetteten Zugangsdaten auslesen und das
  API-Kontingent des Google-Projekts mitbenutzen (hochladen kann er trotzdem nur in seinen eigenen Kanal).
