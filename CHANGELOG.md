# Changelog

## Smart Advisor V14 – Arme vollständig (Testvorschau `advisor-preview`)

- **Ruhender Arm ergänzt.** Die Freistellung der Illustration hatte einen Keil aus dem Oberarm geschnitten und
  darunter einen hellblauen Rest des alten Hintergrunds stehen lassen. `build_rig.py` repariert die Vorlage jetzt vor
  dem Zerlegen: Außenkontur zwischen Ärmelbund und Hüfte ergänzt, Hautfarbe glatt interpoliert, Rest entfernt.
- **Behoben: heller Spalt zwischen Ärmel und erhobenem Arm.** Die Mischpixel der Berührungskante gehörten zu keiner
  Ebene. Der Arm bekommt sie mit reiner Hautfarbe und anteiliger Deckkraft, der Torso läuft darunter durch.
- **Behoben: weißer Saum und dunkle Tupfer unter dem Ellbogen** (Reste des alten Hintergrunds in der Arm-Ebene) und
  ein kleines Loch im Shirt neben dem Ellbogen.
- Standbild ist jetzt `avatar/still.webp` (reparierte Illustration) statt des eingebetteten Originals; `index.html`
  dadurch 46 KB kleiner. Skripte und Ebenen tragen `?v=14` gegen gemischte Zwischenspeicher-Stände.

## Smart Advisor V13 – Mund, Lid und Arm aus Originalpixeln (Testvorschau `advisor-preview`)

- **Grundsatz geändert:** Es wird nichts mehr nachgezeichnet, was die Illustration schon enthält. Mund, Lid und Arm
  bestehen aus Originalpixeln; bewegt werden sauber getrennte Bildteile.
- **Mund sitzt exakt im Gesicht.** Kiefer-Rig statt Vektormund: Oberlippe und Zähne stehen fest, die Unterlippe wird
  spaltenweise um die dort gemessene Öffnungshöhe verschoben. An den Mundwinkeln ist diese Höhe 0 – sie bewegen sich nie.
- **Behoben: Reste der alten Armposition.** Der Torso enthielt eine verschmierte „Rekonstruktion“ hinter dem Arm und
  einen Unterarmstumpf. Der Unterarm liegt aber neben dem Oberkörper – es gab nichts zu rekonstruieren. Arm und Torso
  sind jetzt überlappungsfrei getrennt.
- **Behoben: doppelte Hand.** Unterarm und Hand waren zwei überlappende Ebenen. Jetzt ein starres Arm-Teil, das um
  den Ellbogen dreht.
- **Behoben: Aussparungen am Ärmel.** Ärmelkante durchgezogen und nur aus Shirtpixeln gefüllt, Einzelpixel entfernt.
- **Behoben: schwarze Konturen und doppelte Brauen.** Die Brauen-Ebenen enthielten eine Haarsträhne, Haar und die
  Oberlidkante des rechten Auges – beim Brauenheben wanderten diese Teile mit. Brauen jetzt über enge Polygone
  freigestellt; Parallaxe der Gesichtsteile entfernt.
- **Lidschluss aus der Originalwimper:** Die Oberlidkante wandert spaltenweise nach unten, darüber liegt Lidhaut aus
  fortgesetzten Umgebungstönen. Kein umrandeter Fleck mehr.
- Bewegungen zurückgenommen: ruhigere Kopfbewegung, Gesten nur noch als weiche Armdrehung, keine Geste beim Warten.
- Zeichenzeit 0,3 ms in Ruhe, 0,8 ms beim Sprechen; bei 6-facher CPU-Drosselung 0,8 bzw. 5,8 ms.

## Smart Advisor V12 – Zipfel am Mundwinkel entfernt (Testvorschau `advisor-preview`)

- **Behoben: dunkler, spitzer Zipfel am rechten Mundwinkel.** Er stammte nicht aus der Mundzeichnung, sondern aus der
  Kopfbasis: die Mundretusche hatte die Lachfalte des Originals (x 190–196, y 163–170) stehen lassen, weil sie knapp
  außerhalb des Retuschepolygons lag. Der Rest des alten, weit geöffneten Lächelns ragte neben dem gezeichneten Mund
  heraus. Polygon erweitert, weiche Kante von 1 auf 2 px; Nase, Nasenloch, Kinn und Wangenmodellierung bleiben erhalten.
- **Behoben: Lippe lief selbst spitz aus.** Lippenkanten enden jetzt 1,1 px vor dem Mundwinkel mit 1,1 px Resthöhe
  (stumpfer Abschluss), flachere Profilexponenten, Asymmetrie von 0,40 auf 0,22, Mundwinkelhebung von −4,8 auf −4,2.
- **Neu: Lachfalte an den Mundwinkeln wird gezeichnet** und skaliert mit dem Lächeln mit, statt aus dem Standbild zu
  stammen. Zähne etwas höher und heller.
- Augen, Brauen, Lidschluss, Körperbewegungen, Gesten, Design und Beratungsablauf unverändert.
- Zeichenzeit beim Sprechen 1,0 ms pro Bild, bei 6-facher CPU-Drosselung 7,5 ms.

## Smart Advisor V11 – Mundform korrigiert (Testvorschau `advisor-preview`)

- **Behoben: Mund wirkte schief und unnatürlich.** Vier Ursachen, alle an der Wurzel beseitigt:
  - Der Mund saß 2,5 px zu hoch und 2,7 px zu weit rechts, die Achse war mit −11,5° zu steil – der rechte Mundwinkel
    landete auf der Wange. Mundwinkel im Original neu eingemessen (links 139,8/183,8, rechts 192,7/172,2), daraus
    Mittelpunkt 167,0/181,4, Achse −12,4°, Breite 54,5; Treffgenauigkeit jetzt unter 1 px.
  - Der Mund war symmetrisch aufgebaut. In der Dreiviertelansicht des Kopfes wirkt das wie ein schräger Strich.
    Jetzt perspektivisch asymmetrisch: abgewandte Hälfte verkürzt und 40 % schlanker, zugewandte voller.
  - Die Lippen waren halb so dick wie in der Illustration. Oberlippe jetzt 4,4 px mit dunkler Lippenkante,
    Unterlippe 8,4 px mit kräftigerem Glanzlicht; Lippenfarben an der Illustration neu abgenommen.
  - Die Zähne waren ein gleichmäßiger Streifen über die volle Breite. Sie folgen jetzt der Mundkurve, laufen zu den
    Mundwinkeln aus und sind bei gespitztem Mund um 72 % zurückgenommen.
- **Neu: Ruheposition ist ein leicht geöffnetes Lächeln** mit sichtbaren Zähnen statt eines geschlossenen Strichs –
  näher an der Illustration.
- Augen, Brauen, Lidschluss, Körperbewegungen, Gesten, Design und Beratungsablauf unverändert aus V10.
- Zeichenzeit beim Sprechen 1,2 ms pro Bild, bei 6-facher CPU-Drosselung 8,0 ms; in Ruhe 0,2 bzw. 1,4 ms.

## Smart Advisor V10 – Gesichtsanimation überarbeitet (Testvorschau `advisor-preview`)

- **Behoben: dunkles, blasenförmiges Element im Augenbereich.** Ursache: der Augapfel war als ovaler Bildausschnitt
  freigestellt und die Iris darin per Inpainting entfernt – das hinterließ einen dunklen Fleck im Augenweiß, und der
  ovale Ausschnitt lag auf glattgerechneter Haut. Jetzt bleibt das Auge in der Kopfbasis im Original; nur die Iris wird
  ersetzt, das Augenweiß ausschließlich aus echten Sklera-Pixeln rekonstruiert, die Iris exakt auf die Lidspalte beschnitten.
- **Behoben: doppelte Augenbrauen.** Ursache: Sprite und Retusche verwendeten unterschiedlich enge Masken, die weichen
  Außenkanten der Originalbraue blieben stehen. Jetzt dieselbe Maske für beides; in Ruhestellung pixelgleich zum Original.
- **Behoben: künstliche, überlappende Mundbewegung.** Der Mund ist jetzt eine geschlossene Lippensilhouette, in die
  Oberlippe, Mundhöhle, Zähne und Glanzlicht nacheinander eingesetzt werden – Überlagerungen sind ausgeschlossen.
  Maximale Öffnung von 24,5 auf 15,5 px zurückgenommen, Zähne blenden erst ab spürbarer Öffnung ein, Konsonanten nur
  zu 70 % der Zielform (Koartikulation), weichere Federung, ruhigere Ruheposition in Sprechpausen.
- **Behoben: flaches Untergesicht.** Die Mundretusche löschte Nasenloch, Kinnfalte und Lachfalte mit. Sie trifft jetzt
  nur noch Lippen, Zähne und Mundhöhle.
- **Neu: Lidschluss wird gezeichnet** statt aus Bildteilen zusammengesetzt – Hautverlauf aus gemessenen Hauttönen,
  Lidfalte und Wimpernkante, über eine weiche Maske auf die Lidspalte begrenzt. Kein Rand, keine Doppelkontur.
- Mund wird in einem Zwischenpuffer minimal weichgezeichnet, damit er sich in die gemalte Oberfläche einfügt;
  Puffer wird nur bei Formänderung neu erzeugt.
- Visem-Abdeckung über alle zwölf Sprachen gemessen: 98–100 % der Buchstaben.
- Zeichenzeit pro Bild: 0,2 ms in Ruhe, 0,7 ms beim Sprechen; bei 6-facher CPU-Drosselung 2,7 bzw. 5,5 ms.
- Körperbewegungen, Gesten, Design und Beratungsablauf unverändert aus V9.

## Smart Advisor V9 – animierte Beraterin (Testvorschau `advisor-preview`)

- **Neu: Die Beraterin ist animiert.** Die bestehende Illustration wurde in elf einzeln bewegliche Ebenen zerlegt
  (Kopf, Augäpfel, Iris, Brauen, Torso, Unterarm, Hand); verdeckte Flächen hinter Mund, Augen, Brauen und Arm sind
  rekonstruiert. Rendering über eigene Canvas-2D-Engine (`advisor-preview/avatar/avatar-engine.js`), ohne Bibliothek,
  ohne Lizenz, ohne externen Dienst.
- **Neu: Bewegungen** – Winken zur Begrüßung, ruhige Kopfbewegungen, Blinzeln, Atmung, sechs Gesichtsausdrücke,
  Zeigen auf die Antwortmöglichkeiten, nachdenklicher Ausdruck während der Auswertung, positive Reaktion bei der
  Empfehlung, freundliche Verabschiedung. Beim Warten auf eine Antwort steht die Figur ruhig.
- **Neu: Mundbewegung** – elf Viseme, vektoriell im Stil der Illustration gezeichnet und gefedert ineinander
  übergeblendet, synchron zum fließenden Text; Satzzeichen erzeugen Sprechpausen. Keine Bildverzerrung mehr.
- **Neu: optionale Sprachausgabe** (`avatar-voice.js`) – nur nach ausdrücklicher Aktivierung und ausschließlich über
  lokal installierte Systemstimmen; ohne passende Stimme bleibt die Textberatung vollständig nutzbar.
- Design, Gesprächsaufbau, zehn Fragen, sechs Gesprächsstile, zwölf Sprachen mit Flaggen und RTL, Pixel-Priorisierung,
  Versicherung, Zubehör und Testübergabe unverändert aus V8.
- `prefers-reduced-motion` und der Schalter „Animation aus“ halten die Figur an. Zeichenzeit 0,6 ms pro Bild bei
  6-facher CPU-Drosselung; Selbstdrosselung auf 30/20 Bilder je Sekunde auf langsamen Geräten.
- Version 8 unverändert gesichert unter `advisor-preview/backup-v8/`.
- Bauskript und Prüfseiten: `tools/avatar-build/`. Übergabedokument: `advisor-preview/HANDOVER.md`.

## 57.0.0-beta.2 – Archivierung zuverlässig (nur Beta)

- **Behoben: Archivierungen überschrieben sich gegenseitig.** Gleicher Dateiname (Kunde/Rufnummer + Shop + Typ + Tag, z. B.
  jedes „keinName“-Angebot eines Shops am selben Tag) überschrieb SharePoint-Datei und Suchindex-Eintrag des Kollegen →
  „A findet seine Archivierung nicht, B sieht sie“. Jetzt eindeutiges Kennzeichen hinter der Kennung
  (`PENCIL_Mueller--1415k7q_Aalen_Angebot_2026-11-27.pdf`), Flow-Positionen und Betreff unverändert.
- **Behoben: Nachsenden unter fremder Anmeldung** (geteilte Tablets): Eigentümer, Name und Shop bleiben beim Mitarbeiter, der archiviert hat.
- **Behoben: geparkte Vorgänge wurden nach 24 h still gelöscht**; nur eigene sichtbar, Löschen nur mit Rückfrage.
- **Behoben: Schein-Erfolg.** „Archivierung erfolgreich“ erst, wenn die Datei in SharePoint gefunden wurde (Flow V3 `exists`);
  sonst „wird überprüft“, „übergeben“, „ausstehend“ oder „fehlgeschlagen“.
- **Neu: Archiv-Ausgang** (`frontend/services/archive-queue.js`): dauerhafte Speicherung vor dem Versand, automatische
  Wiederholung, Prüfung im Hintergrund, „Erneut senden“, technisches Protokoll ohne Kundendaten.
- **Behoben: „Meine Archivierungen“** zeigte ab 300 Einträgen keine neuen mehr; frühere Shops (Springer) fehlten.
- **Behoben:** Springer/Admin übernahm die Filiale des vorherigen Mitarbeiters am Tablet.
- Zeitlimit nach Dateigröße, lokales Datum statt UTC.
- **Neu: Archiv-Diagnose (Admin, nur lesend).**
- Details, Restrisiken und empfohlene Flow-Anpassungen: `docs/ARCHIVIERUNG.md`.

## Smart Capture QR-Import (Branch feature/hetec-smart-capture, nicht produktiv freigegeben)

- **Neu:** Smart-Scan-Dialog – Importweg „Smart Capture – QR-Code scannen“: Angebot vom PC (HeTec Smart Capture) per QR-Code
  übernehmen, ohne OCR auf dem Tablet. Prüfung von Protokoll, Version, Ablauf (2 Min.), Prüfsumme, Allowlist und
  personenbezogenen Daten; Bestätigung durch den Mitarbeiter; Ergänzen/Ersetzen/Abbrechen; Schutz gegen doppelte Übernahme;
  Mehrfach-QR. Foto-Import und Datei-Import unverändert. Details: docs/SMART-CAPTURE.md.

## 57.0.0-beta.1 – HeTec Independent Architecture (Entwicklungsstand, nicht produktiv freigegeben)

Ausgangsstand: 56.0-beta.4. Produktive Freigabe erst nach Abnahme auf echter Infrastruktur und echten Geräten.

### Neue Funktionen
- **Eigenes Backend (HeTec Backend Core):** PHP-8.2-REST-API mit MariaDB, ohne Firebase/Google; läuft auf klassischem Webhosting.
- **Microsoft-Anmeldung (Entra ID, @hetec-gmbh.de):** OIDC mit PKCE, Single-Tenant, Freigabe neuer Konten durch Admins.
- **Verwaltung `/admin/`:** Benutzer freigeben/sperren, Rollen (Hauptadmin, Admin, Filialbetreuer, Shop-Leiter,
  Mitarbeiter, Azubi), Stamm-/Zusatz-Shops, Springer, Sitzungen beenden, News, Statistik-Übersicht, Protokoll.
- **Offline-Warteschlange (IndexedDB)** je Benutzer, zeitlich begrenzter Offline-Betrieb (12 h), Benutzerwechsel sicher.
- **Update-System:** versionierter Service Worker, neue Version lädt im Hintergrund und wird erst ohne laufende Beratung aktiviert.
- **Release-Build + SFTP-Deployment** für Hetzner (versionierte Verzeichnisse, atomares Umschalten, Rollback).
- **Firestore-Migration:** Export-Werkzeug, Import mit Testlauf, Bericht, Wiederholbarkeit und Rücknahme.
- **Preis-Schutz** für alle Preis-Bots (Sprungprüfung mit Bestätigung, Statusprotokoll).

### Architekturänderungen
- Smart Scan aus `index.html` in `frontend/smart-scan/` (Parser, Vorverarbeitung, Engine, neuronale OCR, Übernahme,
  Kamera, Oberfläche) und `frontend/styles/smart-scan.css`.
- Alle Datenzugriffe über `PSBackend` (`frontend/services/`); Firebase nur noch als entfernbarer Migrationsadapter.
- Alle Bibliotheken selbst gehostet (`vendor/`, Herkunft und SHA-256 in `vendor/manifest.json`); Tailwind statisch.

### Entfernte Abhängigkeiten (im Zielsystem)
- Firebase Auth/Firestore/SDK, Google Cloud Function (Vertex AI/Gemini), gstatic, cdn.tailwindcss.com, jsDelivr, cdnjs,
  api.qrserver.com (QR), api.mymemory.translated.net (Übersetzung), Python (Tests), Patch-Workflows.

### Sicherheitsverbesserungen
- Kundendaten (gespeicherte Angebote, Suchindex, Downloads) verschlüsselt (libsodium); Suchschlüssel als HMAC.
- Content-Security-Policy mit Netzwerk-Allowlist; Netzwerk-Allowlist zusätzlich im Frontend; automatisierter Test.
- Serverseitige Rechte je Shop, CSRF-Schutz, Rate Limiting, Audit-Protokoll, DB-Sitzungen mit sofortigem Widerruf.
- Download-Links zu Kundenformularen gehen nicht mehr an einen externen QR-Dienst.

- Unabhängige Sicherheitsprüfung durchgeführt, alle hoch/mittel-Befunde behoben (docs/SECURITY.md):
  Power-Automate-Flows über das Backend (signierte URLs/Schlüssel nicht mehr im Browser), Admin-Freigabe nach
  Verknüpfung migrierter Konten, Statistik-Name/Ausnahme serverseitig, Archivsuche nur mit Recht, sichere Import-Rücknahme.

### Behobene Fehler
- **Neuronale OCR (PaddleOCR) lief nie** (`document is not defined` im Worker) – Smart Scan nutzte unbemerkt nur
  Tesseract. Behoben; OCR-Paket von 129 MB auf 41 MB verkleinert.
- **Einmal- und Monatssumme konnten vertauscht werden** (Zeilenversatz bei unscharfen/teilweisen Fotos). Plausibilitätsschutz.
- o2-TV-Preis-Bot war inaktiv (Workflow im falschen Verzeichnis).
- Offline-Warteschlange: nach Wiederverbindung sofortiges Senden statt Wartezeit.

### Bekannte Einschränkungen
- Nicht getestet: echte Microsoft-Anmeldung, echtes Hetzner-Hosting, echte Tablets/iPads, Safari/WebKit (lokal nicht
  installierbar; CI führt WebKit aus).
- Archivsuche braucht eine Anpassung des Power-Automate-Flows (Secret-Header statt Firebase-Token).
- Freitext-Übersetzung und Cloud-Handschrifterkennung sind im HeTec-Betrieb aus Datenschutzgründen nicht verfügbar.
- `index.html` enthält weiterhin die Beratungslogik inline (`script-src 'unsafe-inline'` nötig).
