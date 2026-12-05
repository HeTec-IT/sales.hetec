# HeTec Smart Advisor – Übergabe Version 13

Stand: 05.12.2026
Testversion: <https://hetec-it.github.io/sales.hetec/advisor-preview/?v=13>
Vorgängerstände: V8 (`cc9eed2`, Standbild), V9–V12 (`a8101c8` … `835616c`)

Version 8 ist unverändert gesichert unter `advisor-preview/backup-v8/index.html`.

---

## 1. Grundsatz seit Version 13

**Es wird nichts neu gezeichnet, was die Illustration schon enthält.**
V9–V12 haben den Mund als Vektorgrafik nachgebaut und das Lid mit gemessenen
Farben gefüllt. Beides passte nie ganz zum gemalten Gesicht. Jetzt bestehen
Mund, Lid und Arm ausschließlich aus **Originalpixeln**; bewegt werden nur
sauber getrennte Bildteile. In Ruhestellung mit vollem Lächeln ist die Figur
pixelgleich zur Illustration.

## 2. Was Version 13 behebt – Ursache und Lösung

| Beobachtung | Tatsächliche Ursache | Lösung |
|---|---|---|
| Mund sitzt nicht im Gesicht, Mundwinkel versetzt | Der Mund war eine nachgezeichnete Vektorform; Lage, Winkel und Farbe konnten das Original nur annähern. | **Kiefer-Rig aus dem Originalmund.** `mouth_upper` (Oberlippe, Zähne, Mundhöhle) steht fest. `mouth_lower` (Unterlippe) wird in halben Pixelspalten nach oben geschoben; die Verschiebung je Spalte ist die dort gemessene Öffnungshöhe. An den Mundwinkeln ist diese Höhe 0 – sie bewegen sich nie. |
| Reste der alten Arm-/Handposition | Der Torso enthielt eine „rekonstruierte“ Fläche hinter dem Arm (verschmierte Haut- und Schattentöne, x 258–322 / y 404–505) sowie den Unterarmstumpf unterhalb einer künstlichen Schnittlinie. Tatsächlich liegt der Unterarm **neben** dem Oberkörper vor transparentem Hintergrund – dort gab es nichts zu rekonstruieren. | Arm und Torso werden überlappungsfrei getrennt: Arm = Hautfläche samt Schattenkante, Torso = alles Übrige. Keine Rekonstruktion mehr, außer einer durchlaufenden Ärmelkante (siehe unten). |
| Doppelte Hand | Unterarm und Hand waren zwei Ebenen mit 13 px Überlappung; beim Drehen der Hand blieb der Handansatz der Unterarm-Ebene stehen. | **Ein starres Arm-Teil** (`arm`), das um den Ellbogen dreht. Kein Handgelenk mehr. |
| Aussparungen an Ärmel und Ellbogen | Wo der Arm am Ärmel anlag, folgte die Torso-Kante der Armkontur (Einbuchtung) und hatte Löcher und Einzelpixel. | Ärmelkante wird als gerade, leicht gewölbte Linie durchgezogen und mit Shirtfarbe gefüllt, die ausschließlich aus Shirtpixeln stammt. Einzelpixel und Stege werden entfernt, Löcher geschlossen. |
| Schwarze Konturen und doppelte Brauen am Auge | Die Brauen-Ebenen enthielten Fremdteile: links eine Haarsträhne, rechts Haar **und die Oberlidkante des rechten Auges**. Beim Brauenheben wanderten diese Teile mit. Zusätzlich verschob eine Parallaxe Iris und Brauen gegenüber dem Auge in der Kopfbasis. | Brauen über enge Polygone freigestellt. Parallaxe der Gesichtsteile vollständig entfernt – sie sitzen immer exakt an ihrer Originalposition. |
| Umrandeter Fleck beim Blinzeln | Das Lid war eine Farbfläche; die Originalwimpern blieben darüber stehen und umrandeten sie. | **Lid-Rig aus der Originalwimper.** Die Oberlidkante (`lash_l/r`) wandert spaltenweise nach unten bis zur Unterlidkante. Darüber liegt `lidskin_l/r`: die Hauttöne der Umgebung, in die Lidspalte fortgesetzt. |

## 3. Architektur

```
advisor-preview/
├── index.html              Beratungsoberfläche (Design unverändert aus V8)
├── HANDOVER.md
├── backup-v8/index.html
└── avatar/
    ├── rig.js              erzeugt: Ebenen, Pivots, Spaltenprofile für Mund und Lider
    ├── avatar-engine.js    Renderer + Animationslogik (26 KB, ohne Abhängigkeit)
    ├── avatar-voice.js     optionale Sprachausgabe über lokale Systemstimmen
    ├── source.png          freigestellte Originalillustration (Bauvorlage)
    └── 12 Ebenen-PNGs

tools/avatar-build/
    ├── build_rig.py        erzeugt avatar/ neu (numpy, opencv-python, pillow)
    ├── preview.html        Szenen in Bewegung
    └── viseme-test.html    eingefrorene Einzelzustände: ?set=mouth | eyes | arm
```

Canvas 2D, keine Bibliothek, keine Lizenz, kein externer Dienst. Live2D, Rive
und Spine scheiden weiterhin aus, weil ihre Modelldateien nur in den
jeweiligen Autorenwerkzeugen entstehen.

### Ebenen

| Ebene | Inhalt | Bewegung |
|---|---|---|
| `torso` | Oberkörper mit durchgezogener Ärmelkante; Halsansatz hinter dem Kopf aufgefüllt | Atmung, Gewichtsverlagerung |
| `arm` | Unterarm und Hand als ein Teil | Drehung um den Ellbogen (268 / 478) |
| `head_base` | Kopf im Original; retuschiert sind nur Brauen, Oberlidkanten, Iris und Mund | Nicken, Drehen, Neigen |
| `iris_l/r` | Iris, auf die Lidspalte beschnitten | Blick, max. 1,5 px |
| `lash_l/r` | Oberlidkante mit Wimpern | Lidschluss, spaltenweise |
| `lidskin_l/r` | Lidhaut (fortgesetzte Umgebungstöne) | wird beim Lidschluss freigegeben |
| `brow_l/r` | Brauen | Heben, Neigen |
| `mouth_upper` | Oberlippe, Zähne, Mundhöhle | steht fest |
| `mouth_lower` | Unterlippe mit Lippenschatten | Kiefer, spaltenweise |

Zeichenreihenfolge: Torso → Arm → Kopfbasis → Iris → Lidhaut → Wimper →
Brauen → Mund.

## 4. Steuerung

Jede Bewegung ist ein gefederter Parameter (`Spring`): Kopf (Drehen, Nicken,
Rollen, Höhe), Körperneigung, Lidöffnung links/rechts, Blick, Brauen,
`mOpen` (0 = geschlossen, 1 = Lächeln der Illustration), `mNarrow`
(gespitzter Mund, verengt um bis zu 15 %), `armAngle`.

**Mund.** Die Tippanimation ruft je Zeichen `rig.speakGlyph()`. Tabellen für
lateinische, kyrillische und arabische Schrift bilden auf elf Viseme ab
(Abdeckung 98–100 % in allen zwölf Sprachen). Vokale und Satzzeichen lösen
immer aus, Konsonanten nur außerhalb einer Sperre von 80 ms; Konsonanten
werden zu rund 72 %, Vokale zu rund 86 % angefahren. Satzzeichen führen zur
Ruheöffnung. In Sprechpausen gilt die Ruheöffnung des Ausdrucks
(warm 0,62 · zuhörend 0,48 · nachdenklich 0,10 · erfreut 1,0).

**Gesten.** Der Arm dreht als Ganzes, weich ein- und ausgeblendet:
Winken/Verabschieden −6° ± 4,5°, Zeigen −6°, Präsentieren −3,5°,
Freude −8°, Nachdenken +2,5°. Im Ruhezustand ±0,8°. Beim Warten auf eine
Antwort gibt es keine Geste.

**Szenen.** `applyScene()` in `index.html` leitet aus dem Beratungsschritt
eine Szene ab (`welcome`, `question`, `options`, `answered`, `thinking`,
`result`, `summary`, `goodbye`); `rig.setScene()` setzt Ausdruck, Blick und
Geste.

**Sprachausgabe.** Unverändert: nur nach Aktivierung, nur lokale
Systemstimmen (`localService === true`).

## 5. Tests (Chrome 158 über Playwright)

* **Einzelzustände**, jeweils eingefroren und vergrößert geprüft:
  Mund in sechs Öffnungsstufen plus O, U, A, E, M, F · Lid in fünf Stufen ·
  Blick in vier Richtungen · Brauen gehoben und gesenkt · Arm bei −12°, −8°,
  −4°, 0°, +3°, +6° · Kopf in sechs Extremlagen.
* **In Kombination:** Winken, Zeigen, Freude und Nachdenken jeweils während
  des Sprechens, je drei Bilder; zwölf Live-Bilder über 2 s Sprechen mit
  Lidschlag. In keinem Bild Reste, Aussparungen oder Doppelkonturen.
* **Deckungsgleichheit:** Zusammensetzung in Ruhestellung gegen das Original
  verglichen – Augenbereich mittlere Abweichung 3,1 von 765 Farbstufen.
* **Ablauf:** Begrüßung → zehn Fragen → Empfehlung → Versicherung → Zubehör
  → Zusammenfassung → Testübergabe in 1600 × 1000, 1280 × 800 und
  820 × 1180, ohne JS-Fehler. Pixel mittig, markiert, vorausgewählt.
  Sprachwechsel inklusive arabischem RTL. Animation an/aus,
  `prefers-reduced-motion`, Rückfall auf das Standbild ohne `rig.js`.
* **Leistung** (Canvas 1160 × 1306, reine Zeichenzeit pro Bild):
  Ruhe 0,3 ms, Sprechen 0,8 ms; bei 6-facher CPU-Drosselung 0,8 bzw. 5,8 ms.
  Die Engine drosselt sich selbst auf 30/20 Bilder je Sekunde, falls ein
  Gerät länger als 11/22 ms braucht.

## 6. Bekannte Einschränkungen

1. **Keine Ganzkörperfigur.** Die Illustration endet unterhalb der Hüfte.
   Nötig wäre dieselbe Figur als Ganzkörperbild, freigestellt, mind.
   1200 × 2000 px – nach `avatar/source.png` legen, Konstanten in
   `build_rig.py` anpassen, Skript laufen lassen.
2. **Mundformen.** Das Kiefer-Rig kann öffnen, schließen und leicht spitzen,
   aber keine Form erzeugen, die die Illustration nicht hergibt. Ein echtes
   „O“ ist eine verengte halboffene Stellung. Dafür sitzt jede Stellung
   exakt im Gesicht.
3. **Arm.** Er dreht nur um den Ellbogen; Handgelenk und Finger sind starr.
   Nach außen (positive Winkel) ist die Drehung auf wenige Grad begrenzt,
   weil sich sonst die Achsel öffnet.
4. **Ruhender Arm** (im Bild links unten) ist am Bildrand abgeschnitten und
   bleibt unbewegt.
5. **Sprachausgabe** hängt von den auf dem Tablet installierten Stimmen ab.
6. **Produktdaten** sind weiterhin Testdaten.

## 7. Hinweise für die Weiterarbeit

* Beratungslogik liegt unverändert als Inline-Skript in `index.html`.
* Engine-Zugriff zum Prüfen: `window.hetecAvatar`, z. B.
  `hetecAvatar.playGesture('wave')`, `hetecAvatar.p.mOpen.set(0.3)`,
  `hetecAvatar.setExpression('thinking')`.
* Ebenen nie von Hand bearbeiten – immer `python3 tools/avatar-build/build_rig.py`.
  Vermessene Geometrie (Lidspalten, Brauenpolygone, Mundpolygon, Ellbogen)
  steht oben im Skript.
* Regel für jede neue Ebene: **Sprite und Retusche der Kopfbasis benutzen
  dieselbe Maske.** Sonst entstehen wieder Doppelkonturen.
* Prüfseiten: `python3 -m http.server` im Repo-Wurzelverzeichnis, dann
  `/tools/avatar-build/viseme-test.html?set=mouth` (bzw. `eyes`, `arm`).
