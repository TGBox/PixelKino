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
