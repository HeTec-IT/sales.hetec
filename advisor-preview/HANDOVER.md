# HeTec Smart Advisor – Übergabe Version 9

Stand: 05.12.2026 · Vorgängerstand: Version 8 (`cc9eed2`)
Testversion: <https://hetec-it.github.io/sales.hetec/advisor-preview/?v=9>

Version 8 ist unverändert gesichert unter
`advisor-preview/backup-v8/index.html`
(<https://hetec-it.github.io/sales.hetec/advisor-preview/backup-v8/>).

---

## 1. Was sich geändert hat

Das Design, der Gesprächsaufbau, die zehn Fragen, die sechs Gesprächsstile,
die zwölf Sprachen, die Pixel-Priorisierung, Versicherung, Zubehör und die
Testübergabe sind **unverändert** übernommen. Neu ist ausschließlich die
Darstellung der Beraterin: aus dem Standbild wurde eine animierte Figur.

Die Illustration wurde dafür in einzeln bewegliche Ebenen zerlegt
(Kopf, Augäpfel, Iris, Brauen, Torso, Unterarm, Hand). Verdeckte Flächen –
die Haut hinter Mund, Augen und Brauen sowie das Shirt hinter dem Arm –
wurden rekonstruiert, damit sich die Teile voreinander bewegen können, ohne
Löcher zu hinterlassen. Der Mund wird nicht mehr verzerrt, sondern pro Bild
als Vektorform im Stil der Illustration neu gezeichnet.

---

## 2. Technische Architektur

```
advisor-preview/
├── index.html              Beratungsoberfläche (V9, Design aus V8)
├── HANDOVER.md             dieses Dokument
├── backup-v8/index.html    unveränderte Sicherung von Version 8
└── avatar/
    ├── rig.js              Ebenenliste, Pivots, Gesichtsgeometrie, Palette
    ├── avatar-engine.js    Renderer + Animationslogik (ca. 20 KB, ohne Abhängigkeit)
    ├── avatar-voice.js     optionale Sprachausgabe über lokale Systemstimmen
    ├── source.png          freigestellte Originalillustration (Bauvorlage)
    └── *.png               elf Ebenenbilder, zugeschnitten mit Quell-Offset

tools/avatar-build/
    ├── build_rig.py        erzeugt avatar/ neu aus der V8-Illustration
    ├── preview.html        Werkstattansicht aller Szenen
    └── viseme-test.html    Einzelbilder aller Mundformen und Lidstellungen
```

`index.html` lädt die drei Skripte vor dem bestehenden Inline-Skript. Die
Beratungslogik selbst wurde nur an sechs Stellen ergänzt (siehe Abschnitt 4).

### Zeichenweg

1. `rig.js` liefert Geometrie, `avatar-engine.js` lädt die elf PNG-Ebenen.
2. Bei jeder Größenänderung werden die Ebenen **einmalig** in die
   Zielauflösung vorskaliert. Pro Bild wird danach 1:1 geblittet.
3. Pro Bild: Körper → Unterarm → Hand → Kopf → Augäpfel/Iris → Brauen → Mund.
4. Die Gesichtsteile bewegen sich relativ zum Kopf (Parallaxe). Das erzeugt
   bei Kopfdrehungen den räumlichen Eindruck, ohne 3D-Modell.

---

## 3. Verwendete Animationstechnologie und die geprüften Alternativen

Umgesetzt ist eine **2D-Skelett- und Ebenenanimation nach Live2D-Prinzip**
mit eigenem Canvas-2D-Renderer, dazu **viseme-basierte, vektoriell
gezeichnete Mundformen**. Alles läuft lokal, ohne Bibliothek, ohne Lizenz
und ohne externen Dienst.

| Geprüft | Ergebnis |
|---|---|
| **Live2D Cubism** | Die Laufzeit (Cubism Core) ist proprietär und lizenzpflichtig, und ein `.moc3`-Modell lässt sich nur im kostenpflichtigen Cubism Editor erzeugen – aus einem einzelnen PNG heraus nicht automatisierbar. Verworfen. |
| **Rive** | Die Laufzeit ist frei, die `.riv`-Datei entsteht aber nur im Rive-Editor. Ohne Autorenwerkzeug kein Modell. Verworfen, bleibt als späterer Weg offen. |
| **Spine (2D-Skelett)** | Lizenzpflichtiger Editor, Laufzeitlizenz an den Editorkauf gebunden. Verworfen. |
| **WebGL / Three.js** | Technisch möglich, bringt für elf Ebenen aber keinen sichtbaren Gewinn gegenüber Canvas 2D und erhöht das Ausfallrisiko auf älteren Tablets. Gemessene Zeichenzeit mit Canvas 2D: 0,1 ms pro Bild (siehe Abschnitt 8). Verworfen. |
| **Animierbares 3D-Modell** | Würde Gesicht, Frisur und Kleidung neu modellieren – die bestehende optische Identität ginge verloren. Verworfen. |
| **Separat animierbare Gesichtsebenen** | **Übernommen.** Kern der Lösung. |
| **Viseme-basierte Mundanimation** | **Übernommen**, zusätzlich vektoriell statt als Bildaustausch, damit weiche Übergänge möglich sind. |
| **Vorgerenderte lokale Animationssequenzen** | Für elf Mundformen × sechs Ausdrücke × zwölf Sprachen nicht sinnvoll speicherbar und nicht mit fließendem Text synchronisierbar. Verworfen. |

Keine kostenpflichtige Schnittstelle, keine Lizenz, kein externer
Avatar-Dienst. Die gesamten Animationsdateien liegen im Repository
(351 KB übertragen).

---

## 4. Geänderte Dateien

| Datei | Änderung |
|---|---|
| `advisor-preview/index.html` | `<canvas class="avatar" id="avatarCanvas">` neben dem bisherigen Standbild (das als Rückfallebene bleibt); Schalter „Stimme“ in der Steuerleiste; drei zusätzliche `<script>`-Tags; CSS-Block „V9“; Versionskennzeichnung V8 → V9; Anbindung in `setSpeaking`, `syncMotion`, `say`, `render` |
| `advisor-preview/avatar/*` | **neu** – Ebenen, Rig-Daten, Engine, Sprachausgabe |
| `advisor-preview/backup-v8/index.html` | **neu** – Sicherung |
| `advisor-preview/HANDOVER.md` | **neu** |
| `tools/avatar-build/*` | **neu** – Bauskript und zwei Prüfseiten |

Die Eingriffe in die bestehende Beratungslogik im Einzelnen:

1. `setSpeaking()` meldet den Sprechzustand zusätzlich an das Rig.
2. `syncMotion()` schaltet das Rig mit und aktualisiert den Stimmen-Schalter.
3. Der Avatarblock (vorher `stillAvatar.hidden=false; mouthRender=null;`)
   enthält jetzt Rig-Aufbau, Sprachausgabe und Szenensteuerung.
4. `say()` bricht eine laufende Sprachausgabe ab und startet bei Bedarf eine neue.
5. Die Tippschleife in `say()` ruft `rig.speakGlyph(zeichen)` auf.
6. `render()` ruft am Ende `applyScene()`.

Nichts außerhalb von `advisor-preview/` und `tools/avatar-build/` wurde
angefasst. `HeTec-IT/PS-Dashboard`, DomainFactory, Microsoft Entra, Pencil
Selling und alle Produktivumgebungen bleiben unberührt.

---

## 5. Avatar-Assets

`tools/avatar-build/build_rig.py` erzeugt den Ordner `advisor-preview/avatar/`
deterministisch neu:

```bash
python3 tools/avatar-build/build_rig.py     # benötigt numpy, opencv-python, pillow
```

Quelle ist `advisor-preview/avatar/source.png`; fehlt die Datei, wird sie aus
der eingebetteten WebP-Grafik der V8-Sicherung extrahiert.

| Ebene | Inhalt | Bewegung |
|---|---|---|
| `torso` | Shirt, Schultern, ruhender Arm, Lanyard; Hals und Shirt hinter Kopf und Arm rekonstruiert | Atmung, Gewichtsverlagerung |
| `forearm`, `hand` | erhobener Unterarm und Hand, am Handgelenk getrennt mit Überlappung | Drehung um Ellbogen bzw. Handgelenk |
| `head_base` | Kopf und Haar; Augen, Brauen und Mund herausretuschiert (Hautfeld per Diffusion aus echten Hautpixeln) | Nicken, Drehen, Neigen |
| `sclera_l/r` | Augapfel mit Wimpern, Iris herausretuschiert | Lidschluss |
| `iris_l/r` | Iris mit Glanzlicht | Blickrichtung |
| `brow_l/r` | Brauen, nur über ihre Dunkelheit freigestellt | Heben, Neigen |
| `mouth_joy` | Originalmund als Referenz. **Wird zur Laufzeit nicht gezeichnet** – der Mund entsteht vektoriell. | – |

Die Zerlegung ist verlustfrei: wieder übereinandergelegt ergeben die Ebenen
die Originalillustration (mittlere Abweichung 1,6 von 765 möglichen
Farbstufen).

Vermessene Geometrie (Pivots, Augen-, Brauen- und Mundlage) steht als
Konstanten oben in `build_rig.py` und landet in `rig.js`. Wird die
Illustration ausgetauscht, sind nur diese Konstanten anzupassen.

---

## 6. Steuerung der Bewegungen

### Modellparameter

Jede Bewegung ist ein gefederter Parameter (`Spring`, Eigenfrequenz und
Dämpfung, teilschrittweise integriert – auch bei Bildaussetzern stabil):
Kopfdrehung/-neigung/-rollen, Körperneigung, Atmung, Lidschluss links und
rechts, Blickrichtung, Brauenhöhe und -neigung, Lächeln, Zusammenkneifen,
fünf Mundparameter (Öffnung, Breite, Rundung, Lippendruck, Zahn-auf-Lippe),
Armwinkel, Handwinkel, Armhöhe.

### Eigenbewegung im Ruhezustand

Zwei überlagerte Rauschkanäle bewegen Kopf und Körper langsam und
unregelmäßig; dazu Atmung (ca. 1 Hz), Blinzeln alle 2,4–6,4 s (gelegentlich
doppelt) und kleine Blicksprünge alle 0,9–3,2 s. Während des Wartens auf
eine Kundenantwort gibt es **keine** Armgeste – die Figur steht ruhig und
aufmerksam.

### Szenen

`applyScene()` in `index.html` leitet aus dem Beratungsschritt eine Szene ab,
`rig.setScene(name)` setzt Ausdruck, Blickziel und Geste:

| Schritt | Szene | Ausdruck · Blick · Geste |
|---|---|---|
| Begrüßungsbildschirm | `welcome` | warm · zum Kunden · **Winken** |
| Frage 1, 3, 4, 6, 7, 9, 10 | `question` | zugewandt · zum Panel · Hand zeigt die Auswahl |
| Frage 2, 5, 8 | `options` | warm · zum Panel · **Zeigen auf die Antwortmöglichkeiten** |
| direkt nach einer Antwort | `answered` | erfreut · zum Kunden |
| Auswertung (1,5 s) | `thinking` | **nachdenklich**, Blick nach oben, Hand sinkt |
| Empfehlung | `result` | erfreut · zum Panel · **kurze positive Geste** |
| Versicherung, Zubehör | `options` | warm · zum Panel · Zeigen |
| Zusammenfassung | `summary` | warm · zum Panel |
| nach der Testübergabe | `goodbye` | freundlich · zum Kunden · **Verabschiedung mit Winken** |

Gesten laufen einmalig ab (1,4–2,3 s) und enden in der Ruhehaltung.
Anatomisch bleibt alles nachvollziehbar: der Unterarm dreht um den Ellbogen,
die Hand um das Handgelenk, beide Teile überlappen sich am Gelenk um 13 px,
sodass keine Lücke entsteht.

### Mundbewegung und fließender Text

Die bestehende Tippanimation gibt ein Zeichen nach dem anderen aus. Jedes
Zeichen wird über `rig.speakGlyph()` auf eines von elf Visemen abgebildet
(`rest, M, F, A, E, I, O, U, C, S, L`) – mit Tabellen für lateinische,
kyrillische und arabische Schrift und einem Rückfall für alles andere.
Damit der Mund nicht im Zeichentakt flackert, lösen Vokale und Satzzeichen
immer aus, Konsonanten nur außerhalb einer Sperre von 75 ms: das ergibt
Silben- statt Zeichentempo. Satzzeichen führen auf `rest` und ein kleines
Nicken – daraus entstehen die Sprechpausen.

Der Mund wird aus den fünf Mundparametern gezeichnet: Mundhöhle, Oberzähne
mit Verlauf, angedeutete Unterzähne und Zunge bei weiter Öffnung,
Unterlippe mit Glanzlicht, Oberlippe, Mundwinkel. Weil die Parameter
gefedert sind, entstehen **weiche Übergänge** zwischen den Mundformen statt
harter Bildwechsel. Im Ruhezustand ergibt sich ein geschlossenes bis leicht
geöffnetes Lächeln, dessen Breite und Öffnung am Ausdruck hängen.

### Lidschluss

Der Augapfel wird nicht gestaucht, sondern von oben beschnitten; darunter
liegt die retuschierte Hautbasis. Auf der Lidkante wird beim Schließen eine
Wimpernlinie eingeblendet, die der Neigung des jeweiligen Auges folgt. Die
Iris wandert beim Schließen minimal nach oben.

---

## 7. Sprachausgabe (optional, standardmäßig aus)

`avatar-voice.js` nutzt die Web-Speech-Schnittstelle, aber **ausschließlich
Stimmen mit `localService === true`**, also im Betriebssystem installierte
Stimmen. Stimmen, die der Browser auf einem Server erzeugt, werden
ausgefiltert – es verlässt kein Beratungstext das Gerät.

* Start nur nach ausdrücklichem Tippen auf „🔈 Stimme aus“ → „🔊 Stimme an“.
* Weibliche Stimmen werden über eine Namensheuristik bevorzugt.
* Sprachcodes: `de-DE, en-IE, tr-TR, ar, pt-BR, es-ES, uk-UA, ru-RU, it-IT, fr-FR, ro-RO, pl-PL` (aus der bestehenden Tabelle `localeCodes`).
* Gibt es für die gewählte Sprache keine lokale Stimme, zeigt der Schalter
  „🔇 Keine lokale Stimme“ und ist deaktiviert. Die Textberatung bleibt
  vollständig nutzbar.
* Läuft die Sprachausgabe, kommen die Mundformen aus den `boundary`-Ereignissen
  (wortweise, intern auf Buchstaben verteilt) statt aus der Tippanimation.

---

## 8. Testergebnisse

Echte Browsertests mit Playwright und Google Chrome 158, jeweils
Begrüßung → zehn Fragen → Empfehlung → Versicherung → Zubehör →
Zusammenfassung → Testübergabe, in drei Formaten:

| Format | Ergebnis |
|---|---|
| 1600 × 1000 (Tablet quer) | vollständig durchlaufen, keine Fehler |
| 1280 × 800 (Galaxy Tab S9 FE quer) | vollständig durchlaufen, keine Fehler |
| 820 × 1180 (iPad hoch) | vollständig durchlaufen, keine Fehler |

Geprüft und bestätigt:

* **Bewegungsnachweis:** sechs aufeinanderfolgende Einzelbilder des Canvas
  über 1,5 s sind alle verschieden – die Figur bewegt sich tatsächlich; ein
  reiner Syntaxtest genügte nicht.
* **Begrüßungsanimation:** Winken läuft beim Öffnen ab.
* **Mundbewegungen:** Bildfolge im Abstand von 110 ms zeigt wechselnde
  Mundformen synchron zum fließenden Text
  (`tools/avatar-build/viseme-test.html` zeigt alle elf Formen einzeln).
* **Blinzeln:** vier Lidstellungen (0 %, 30 %, 60 %, 85 %) einzeln geprüft.
* **Handgesten:** Winken, Zeigen, Nachdenken, Jubeln, Verabschieden.
* **Unterschiedliche Gesichtsausdrücke:** sechs Sätze, einzeln abgebildet
  (`tools/avatar-build/preview.html`).
* **Wechselnde Gesprächsstile:** unverändert aus V8, sechs Stile rotieren.
* **Sprachwechsel:** de, en, tr, ar, pl, ru durchgeschaltet; Arabisch setzt
  `dir="rtl"`; Flaggen und Landessprachen stehen weiterhin in der Auswahl.
* **Google-Pixel-Priorisierung:** Pixel steht mittig, ist als „Unsere
  Empfehlung“ markiert und vorausgewählt; Samsung und Xiaomi daneben.
  Budgetgrenze greift unverändert.
* **Versicherung, Zubehör, Zusammenfassung, Testübergabe:** durchlaufen,
  Bestätigungstext erscheint.
* **Reduzierte Bewegungen:** mit `prefers-reduced-motion: reduce` startet die
  Animationsschleife nicht; die Figur steht in Ruhehaltung.
* **Schalter „Animation an/aus“:** stoppt und startet die Schleife.

**Leistung** (Chrome, Canvas 1160 × 1306):

| CPU-Drosselung | reine Zeichenzeit pro Bild |
|---|---|
| keine | 0,1 ms |
| 4× (Tablet-Nähe) | 0,6 ms |
| 6× | 0,6 ms |

Die Engine kostet damit unter 1 % eines 60-Hz-Bildbudgets. Zusätzlich
drosselt sie sich selbst auf 30 bzw. 20 Bilder/s, falls ein Gerät länger als
11 bzw. 22 ms pro Bild braucht. Die Gerätepixeldichte ist auf 1,75
gedeckelt. Übertragene Animationsdateien: 351 KB, alle lokal.

---

## 9. Bekannte Einschränkungen

1. **Keine Ganzkörperdarstellung.** Die vorhandene Illustration endet knapp
   unterhalb der Hüfte (460 × 586 px). Beine und Füße existieren nicht und
   lassen sich nicht in gleicher optischer Qualität errechnen – dafür wäre
   neue Bildkunst nötig (siehe Abschnitt 10). Auf dem Begrüßungsbildschirm
   wird die Figur deshalb so groß wie möglich gezeigt, aber weiterhin als
   Halbfigur.
2. **Auflösung der Quelle.** Die Illustration ist weich und klein; der Mund
   misst im Original nur rund 56 × 32 px. Der gezeichnete Mund ist darauf
   abgestimmt, wirkt bei sehr starker Vergrößerung aber etwas glatter als
   das Original.
3. **Geschlossene Augen.** Über dem geschlossenen Lid bleibt ein weicher
   Hautschatten aus der Retusche sichtbar. Bei 170 ms Lidschluss fällt das
   nicht auf, bei starkem Zoom schon.
4. **Ruhender Arm.** Der linke Arm der Beraterin (im Bild rechts unten) ist
   am Bildrand abgeschnitten und bleibt deshalb unbewegt. Nur der erhobene
   Arm ist beweglich.
5. **Sprachausgabe.** Verfügbarkeit und Klang hängen vollständig vom
   Betriebssystem ab. Auf vielen Android-Tablets gibt es ab Werk nur
   Deutsch und Englisch lokal; iPadOS bringt für alle zwölf Sprachen
   Stimmen mit, die aber erst heruntergeladen werden müssen
   (Einstellungen → Bedienungshilfen → Gesprochene Inhalte → Stimmen).
6. **Visem-Zuordnung.** Die Abbildung Buchstabe → Mundform ist regelbasiert,
   nicht phonetisch. Für Deutsch, Englisch und die romanischen Sprachen
   trägt das gut; für Arabisch und Ukrainisch ist sie bewusst grob.
7. **Produktdaten.** Weiterhin Testdaten aus V8 – keine echten Geräte,
   Preise oder Angebote.

---

## 10. Offene Aufgaben

### Für Diego: Welche Dateien nötig wären

Für eine **Ganzkörperfigur in gleicher Qualität** (Abschnitt 7 des Auftrags)
wird neue Bildkunst gebraucht. Am wenigsten Aufwand verursacht eine
Nachbestellung beim selben Bildgenerator mit dem bisherigen Stil:

1. `ganzkoerper.png` – dieselbe Beraterin, gleiche Frisur, gleiches blaues
   o2-Poloshirt, gleicher Zeichenstil, **ganze Figur von Kopf bis Füße**,
   frontal bis leicht gedreht, freigestellt auf Transparenz, mindestens
   1200 × 2000 px.
2. Ideal zusätzlich, weil es die Animation spürbar verbessert:
   * `ganzkoerper_arme_unten.png` – dieselbe Figur mit beiden Armen locker
     am Körper (liefert eine zweite, natürliche Ruhehaltung),
   * `kopf_leicht_links.png` und `kopf_leicht_rechts.png` – nur der Kopf,
     je 15° gedreht (ermöglicht echte Kopfdrehung statt Parallaxe).
3. Falls der Bildgenerator Ebenen ausgeben kann, sind getrennte Dateien für
   Haar, Kopf, Oberkörper, Oberarm, Unterarm und Hand ideal – dann entfällt
   die automatische Zerlegung.

Mit (1) allein lässt sich der Begrüßungsbildschirm sofort auf Ganzkörper
umstellen: Datei nach `advisor-preview/avatar/source.png` legen, die
Konstanten im Abschnitt „Vermessene Geometrie“ in `build_rig.py` auf die
neuen Koordinaten setzen und das Skript laufen lassen.

### Technisch offen

* Zweite Ruhehaltung („Arme unten“) und Wechsel zwischen den Haltungen,
  sobald ein passendes Bild vorliegt.
* Echte Kopfdrehung über Mehrfachansichten statt Parallaxe.
* Phonetische statt buchstabenbasierter Visem-Zuordnung, falls die
  Lippensynchronität bei Arabisch und Ukrainisch stören sollte.
* Sprachausgabe-Vorauswahl je Standort (welche Stimmen auf den Tablets
  tatsächlich installiert sind) – erst nach einem Gerätetest sinnvoll.
* Produktdaten gegen echte Tarife und Geräte tauschen; bisher Testdaten.

---

## 11. Hinweise für die Weiterarbeit mit ChatGPT

* Die Beratungslogik liegt unverändert als Inline-Skript in `index.html`.
  Wer nur Fragen, Texte, Sprachen oder Produkte ändert, muss den Avatar
  nicht anfassen.
* Die Engine ist über `window.hetecAvatar` erreichbar. Nützlich zum Prüfen:
  `hetecAvatar.setScene('welcome')`, `hetecAvatar.playGesture('wave')`,
  `hetecAvatar.setExpression('thinking')`, `hetecAvatar.applyViseme('A',1)`.
* Neue Szenen: in `index.html` in `sceneFor()` ergänzen, in
  `avatar-engine.js` in `EXPR` bzw. `setScene` definieren.
* Neue Gesten: in `playGesture()` die Dauer eintragen und in `update()` den
  Bewegungsverlauf ergänzen.
* Ebenen ändern: immer über `tools/avatar-build/build_rig.py`, nie die PNGs
  von Hand bearbeiten – sonst geht die Reproduzierbarkeit verloren.
* Prüfseiten lokal öffnen: `python3 -m http.server` im Repository-Wurzel­
  verzeichnis, dann `/tools/avatar-build/preview.html` und
  `/tools/avatar-build/viseme-test.html`.
