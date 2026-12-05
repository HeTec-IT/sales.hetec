# HeTec Smart Advisor – Übergabe Version 12

Stand: 05.12.2026 · Vorgängerstände: V8 (`cc9eed2`), V9 (`a8101c8`),
V10 (`2d924f8`), V11 (`ea37c72`)
Testversion: <https://hetec-it.github.io/sales.hetec/advisor-preview/?v=12>

Version 8 ist unverändert gesichert unter
`advisor-preview/backup-v8/index.html`
(<https://hetec-it.github.io/sales.hetec/advisor-preview/backup-v8/>).

---

## 0. Was Version 12 gegenüber Version 11 ändert

Rückmeldung zu V11: „Falsch, siehe Mundwinkel!“ – am rechten Mundwinkel hing
ein dunkler, spitz auslaufender Zipfel. Zwei Ursachen:

| Ursache | Behebung |
|---|---|
| **Der Zipfel stammte gar nicht aus der Mundzeichnung, sondern aus der Kopfbasis.** Die Mundretusche hatte die Lachfalte am rechten Mundwinkel der Originalillustration (x 190–196, y 163–170) stehen lassen, weil sie knapp außerhalb des Retuschepolygons lag. Dieser Rest des alten, weit geöffneten Lächelns ragte neben dem gezeichneten Mund heraus. | Retuschepolygon am rechten oberen Rand erweitert (bis x 203 / y 161) und die weiche Kante von 1 auf 2 px vergrößert. Nase, Nasenloch, Kinn- und Wangenmodellierung bleiben erhalten; der Rest ist vollständig verschwunden. |
| **Zusätzlich lief die gezeichnete Lippe selbst spitz aus.** Die Dickenprofile gingen an den Mundwinkeln auf null, bei 40 % Asymmetrie entstand auf der zugewandten Seite ein langer dünner Keil. | Lippenkanten enden jetzt 1,1 px vor dem Mundwinkel mit 1,1 px Resthöhe (stumpfer Abschluss), flachere Profilexponenten (0,92 / 0,82 statt 0,62 / 0,55), Asymmetrie von 0,40 auf 0,22 reduziert, Mundwinkelhebung von −4,8 auf −4,2. |

Dazu: kurze, dezente Lachfalte an beiden Mundwinkeln wird jetzt **gezeichnet**
(mitskalierend mit dem Lächeln) statt aus dem Standbild übernommen, und die
Zähne sind etwas höher und heller.

---

## 0a. Was Version 11 gegenüber Version 10 ändert

Rückmeldung zu V10: „Der Mund ist sehr schief und unnatürlich.“ Die Ursachen
und ihre Behebung:

| Ursache | Behebung |
|---|---|
| **Mund saß 2,5 px zu hoch und 2,7 px zu weit rechts**, die Achse war mit −11,5° zu steil. Dadurch landete der rechte Mundwinkel auf der Wange statt in der Wangenfalte. | Mundwinkel im Original neu eingemessen: links (139,8 / 183,8), rechts (192,7 / 172,2). Daraus Mittelpunkt (167,0 / 181,4), Achse −12,4°, Breite 54,5. Die gezeichneten Mundwinkel treffen die gemessenen jetzt auf unter 1 px genau. |
| **Symmetrische Linsenform.** Der Kopf steht in Dreiviertelansicht; ein symmetrischer Mund wirkt darin wie ein schräger Strich. | Perspektivische Asymmetrie: Die abgewandte (linke) Hälfte ist verkürzt und um 40 % schlanker, die zugewandte (rechte) voller; der Lippenscheitel verschiebt sich zur nahen Seite. |
| **Lippen zu dünn, Mund zu flach.** Ober- und Unterlippe waren mit 4,8 / 6,4 px nur halb so dick wie in der Illustration. | Oberlippe 4,4 px mit dunkler Lippenkante, Unterlippe 8,4 px mit kräftigerem Glanzlicht; Lippenfarben an der Illustration neu abgenommen (rosiger statt bräunlich). |
| **Zähne als gleichmäßiger Streifen** über die volle Mundbreite. | Zähne folgen jetzt derselben Kurve wie die Lippen, laufen zu den Mundwinkeln aus und sind bei gespitztem Mund (O, U) um 72 % zurückgenommen. |
| **Ruheposition war ein geschlossener Strich**, während die Illustration ein offenes, freundliches Lächeln zeigt. | Ruheposition ist jetzt ein leicht geöffnetes Lächeln mit sichtbaren Zähnen, abhängig vom Ausdruck. |

Augen, Brauen, Lidschluss, Körperbewegungen, Gesten, Design und
Beratungsablauf sind unverändert aus Version 10.

---

## 0b. Was Version 10 gegenüber Version 9 ändert

Version 9 hatte drei Darstellungsfehler, deren Ursachen gefunden und beseitigt
wurden – nicht überdeckt, sondern an der Wurzel:

| Beobachtung | Tatsächliche Ursache | Behebung |
|---|---|---|
| Dunkles, blasenförmiges Element im Augenbereich | Der Augapfel war als **ovaler Bildausschnitt** freigestellt und die Iris darin mit `cv2.inpaint` wegretuschiert. Das hinterließ einen dunklen Schmierfleck im Augenweiß, und der ovale Ausschnitt lag auf einer glattgerechneten Hautfläche – beide Ränder wurden als Blase sichtbar, sobald sich Blick oder Kopf bewegten. | Der Augapfel ist **keine eigene Ebene** mehr. Die Kopfbasis behält das Auge im Original; nur die Iris wird ersetzt, und das Augenweiß wird ausschließlich aus echten Sklera-Pixeln diffundiert. Die Iris ist exakt auf die vermessene Lidspalte beschnitten. |
| Doppelte Augenbrauen | Die Braue wurde für das Sprite **eng** über ihre Dunkelheit freigestellt, für die Retusche der Kopfbasis aber mit **demselben engen** Umriss entfernt. Die weichen Außenkanten der Originalbraue blieben dadurch in der Basis stehen – beim Anheben der Braue erschienen zwei. | Sprite und Retusche verwenden jetzt **dieselbe** Maske (zusammenhängende Fläche um einen Saatpunkt, begrenzt auf eine Box, die das Haar ausspart). Bei Ruhestellung ist die Zusammensetzung pixelgleich zum Original. |
| Künstliche, überlappende Mundbewegung | Die Lippen bestanden aus zwei getrennt gezeichneten Formen, die sich bei kleinen Öffnungen überlagerten; zusätzlich hatte die Retusche **die halbe untere Gesichtshälfte** glattgerechnet (Nasenloch, Kinnfalte, Lachfalte verschwanden), sodass der Mund aufgeklebt wirkte. | Der Mund ist jetzt **eine geschlossene Lippensilhouette**, in die Oberlippe, Mundhöhle, Zähne und Glanzlicht nacheinander eingesetzt werden – Überlagerungen sind damit ausgeschlossen. Die Retusche trifft nur noch Lippen, Zähne und Mundhöhle; Nase, Kinn und Falten bleiben erhalten. |

Zusätzlich: Lidschluss neu gelöst (siehe Abschnitt 6), Visem-Amplituden
zurückgenommen, weichere Übergänge, Zähne blenden erst ab einer spürbaren
Öffnung ein, Ruheposition in Sprechpausen deutlich ruhiger.

Die Körperbewegungen, Gesten, das Design und der Beratungsablauf sind
unverändert aus Version 9 übernommen.

---

## 1. Was sich gegenüber Version 8 geändert hat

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
    ├── rig.js              Ebenen, Pivots, vermessene Gesichtsgeometrie, Palette
    ├── avatar-engine.js    Renderer + Animationslogik (ca. 26 KB, ohne Abhängigkeit)
    ├── avatar-voice.js     optionale Sprachausgabe über lokale Systemstimmen
    ├── source.png          freigestellte Originalillustration (Bauvorlage)
    └── *.png               neun Ebenenbilder, zugeschnitten mit Quell-Offset

tools/avatar-build/
    ├── build_rig.py        erzeugt avatar/ neu aus der V8-Illustration
    ├── preview.html        Werkstattansicht aller Szenen
    ├── viseme-test.html    Mundformen, Lidstellungen, Blick und Brauen
    └── mouth-lab.html      Mundzeichnung einzeln, stark vergrößert
```

`index.html` lädt die drei Skripte vor dem bestehenden Inline-Skript. Die
Beratungslogik selbst wurde nur an sechs Stellen ergänzt (siehe Abschnitt 4).

### Zeichenweg

1. `rig.js` liefert Geometrie, `avatar-engine.js` lädt die elf PNG-Ebenen.
2. Bei jeder Größenänderung werden die Ebenen **einmalig** in die
   Zielauflösung vorskaliert. Pro Bild wird danach 1:1 geblittet.
3. Pro Bild: Körper → Unterarm → Hand → Kopfbasis → Iris → geschlossenes Lid
   (nur beim Blinzeln) → Brauen → Mund.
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
| `head_base` | Kopf und Haar **mit allen Originaldetails**; ersetzt sind nur Brauen, Iris und Mund. Das Augenweiß hinter der Iris stammt aus echten Sklera-Pixeln, Haut hinter Brauen und Mund aus echten Hautpixeln (Diffusion) | Nicken, Drehen, Neigen |
| `iris_l/r` | Iris mit Glanzlicht, exakt auf die Lidspalte beschnitten | Blickrichtung |
| `brow_l/r` | Brauenhaare, über ihre Dunkelheit freigestellt – gleiche Maske wie die Retusche | Heben, Neigen |
| `apmask_l/r` | weiche Maske der Lidspalte (nur Alpha). Begrenzt das gezeichnete geschlossene Lid, damit keine harte Kante entsteht | Lidschluss |
| `mouth_joy` | Originalmund als Referenz. **Wird zur Laufzeit nicht gezeichnet** – der Mund entsteht vektoriell. | – |

Die Zerlegung ist verlustarm: in Ruhestellung übereinandergelegt ergeben die
Ebenen im Augen- und Brauenbereich die Originalillustration (mittlere
Abweichung 4,5 von 765 möglichen Farbstufen). Abweichend ist nur der Mund –
dort ersetzt die vektorielle Zeichnung bewusst das offene Lächeln des
Standbildes.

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
Gemessene Abdeckung über alle zwölf Sprachen: 98–100 % der Buchstaben.

Damit der Mund nicht im Zeichentakt flackert, lösen Vokale und Satzzeichen
immer aus, Konsonanten nur außerhalb einer Sperre von 75 ms – das ergibt
Silben- statt Zeichentempo. Konsonanten werden zusätzlich nur zu rund 70 %
der Zielform gefahren (Koartikulation), Vokale zu rund 90 %. Satzzeichen
führen auf `rest` und ein kleines Nicken; daraus entstehen die Sprechpausen.
Die Mundparameter sind gefedert (Eigenfrequenz 19–25, kritisch gedämpft),
sodass **weiche Übergänge** statt harter Bildwechsel entstehen.

Gezeichnet wird in dieser Reihenfolge, jeweils an den Kanten exakt
aneinander anschließend – dadurch sind Überlagerungen ausgeschlossen:

1. weicher Schatten unter der Unterlippe (setzt den Mund ins Kinn),
2. **eine** geschlossene Lippensilhouette mit Farbverlauf,
3. Oberlippe als dunklerer Bereich innerhalb derselben Silhouette,
4. Mundhöhle zwischen den beiden Innenkanten; darin Oberzähne (blenden erst
   ab einer Öffnung von rund 2,6 px ein), angedeutete Zunge und Gaumenschatten,
5. Glanzlicht der Unterlippe,
6. bei `f`/`w`/`v` die Oberzähne auf der Unterlippe,
7. weicher Saum und zarte Innenkontur,
8. Mundwinkel als weiche Vertiefungen.

Die maximale Öffnung liegt bei 18 px (Version 9: 24,5 px) – zurückgenommen,
damit nichts übertrieben wirkt. Im Ruhezustand ergibt sich ein leicht
geöffnetes, freundliches Lächeln mit sichtbaren Zähnen, dessen Breite,
Öffnung und Mundwinkel am Ausdruck hängen.

Die Mundgeometrie ist an der Illustration eingemessen: Mundwinkel links
(139,8 / 183,8) und rechts (192,7 / 172,2), daraus Mittelpunkt
(167,0 / 181,4), Achse −12,4°, Breite 54,5. Weil der Kopf in
Dreiviertelansicht steht, ist der Mund **asymmetrisch** aufgebaut: die
abgewandte Hälfte verkürzt und schlanker, die zugewandte voller. Ohne das
wirkt der gedrehte Mund wie ein schräger Strich.

Der fertige Mund wird in einen kleinen Zwischenpuffer gezeichnet, dort
einmal minimal weichgezeichnet (0,34 px) und als Bild eingesetzt. Dadurch
fügt er sich in die gemalte Oberfläche der Illustration ein, statt als
Vektorgrafik aufzuliegen. Der Puffer wird nur neu erzeugt, wenn sich die
Mundform merklich geändert hat.

### Lidschluss

Der Lidschluss wird **gezeichnet**, nicht aus Bildteilen zusammengesetzt:
eine Hautfläche mit Farbverlauf zwischen zwei am Original gemessenen
Hauttönen (oberhalb und unterhalb der Lidspalte), darüber eine feine
Lidfalte und die Wimpernkante in der gemessenen Wimpernfarbe. Die Kante
folgt der Neigung des jeweiligen Auges und wandert von der oberen Lidkante
nach unten. Das Ganze entsteht in einem Zwischenpuffer und wird über
`apmask_l/r` weich auf die Lidspalte begrenzt – deshalb bleibt kein
sichtbarer Rand und keine „Blase“ zurück. Die Iris wandert beim Schließen
minimal nach oben.

---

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
  Mundformen synchron zum fließenden Text; alle elf Formen zusätzlich
  einzeln bei siebenfacher Vergrößerung geprüft
  (`tools/avatar-build/mouth-lab.html`), dazu eine Reihe mit steigender
  Öffnung, um harte Sprünge auszuschließen.
* **Augenbereich:** Blick in sechs Extremstellungen (links, rechts, oben,
  unten, zwei Diagonalen) bei 2-facher Pixeldichte vergrößert geprüft –
  kein dunkles oder blasenförmiges Element mehr, Wimpern bleiben intakt.
* **Blinzeln:** sechs Lidstellungen (0 %, 15 %, 35 %, 60 %, 80 %, 100 %)
  einzeln geprüft; geschlossenes Auge ohne Rand und ohne Doppelkontur.
* **Augenbrauen:** Ruhestellung pixelgenau gegen das Original verglichen
  (mittlere Abweichung 4,5 von 765), angehoben und geneigt geprüft – keine
  doppelten Brauen, keine stehengebliebenen Schatten.
* **Handgesten:** Winken, Zeigen, Nachdenken, Jubeln, Verabschieden.
* **Unterschiedliche Gesichtsausdrücke:** sechs Sätze, einzeln abgebildet
  (`tools/avatar-build/preview.html`).
* **Wechselnde Gesprächsstile:** unverändert aus V8, sechs Stile rotieren.
* **Sprachwechsel:** alle zwölf Sprachen durchgeschaltet; Visem-Abdeckung
  98–100 % der Buchstaben je Sprache; Arabisch setzt `dir="rtl"`; Flaggen
  und Landessprachen stehen weiterhin in der Auswahl; keine JS-Fehler.
* **Google-Pixel-Priorisierung:** Pixel steht mittig, ist als „Unsere
  Empfehlung“ markiert und vorausgewählt; Samsung und Xiaomi daneben.
  Budgetgrenze greift unverändert.
* **Versicherung, Zubehör, Zusammenfassung, Testübergabe:** durchlaufen,
  Bestätigungstext erscheint.
* **Große Darstellung / Vollbild:** 2560 × 1440 (Canvas 1104 × 1186) und
  1920 × 1200 bei doppelter Pixeldichte (Canvas 1418 × 1656) geprüft – das
  Gesicht bleibt auch stark vergrößert sauber.
* **Kleine Darstellung:** 1024 × 768 bei doppelter Pixeldichte.
* **Reduzierte Bewegungen:** mit `prefers-reduced-motion: reduce` startet die
  Animationsschleife nicht; die Figur steht in Ruhehaltung.
* **Schalter „Animation an/aus“:** stoppt und startet die Schleife.
* **Rückfallebene:** wird `avatar/rig.js` blockiert, erscheint wieder das
  Standbild und die Beratung läuft ohne JS-Fehler weiter.

**Leistung** (Chrome, Canvas 1160 × 1306, reine Zeichenzeit pro Bild):

| CPU-Drosselung | Ruhe / Zuhören | Sprechen (Mund ändert sich jedes Bild) |
|---|---|---|
| keine | 0,2 ms | 0,7 ms |
| 4× (Tablet-Nähe) | 1,3 ms | 4,0 ms |
| 6× | 2,7 ms | 5,5 ms |

Auch im ungünstigsten Fall bleibt die Engine unter einem Drittel des
Bildbudgets bei 60 Hz. Zusätzlich drosselt sie sich selbst auf 30 bzw. 20
Bilder/s, falls ein Gerät länger als 11 bzw. 22 ms pro Bild braucht. Die
Gerätepixeldichte ist auf 1,75 gedeckelt, die Ebenen werden einmalig in
Zielauflösung vorskaliert. Übertragene Animationsdateien: rund 350 KB,
alle lokal.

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
3. **Gezeichneter Mund.** Der Mund ist keine Bildebene, sondern wird pro
   Bild gezeichnet. Das ist die Voraussetzung für weiche Übergänge, bedeutet
   aber: er trifft den Pinselduktus der Illustration nur näherungsweise. Bei
   sehr starker Vergrößerung wirkt er etwas glatter als der Rest des
   Gesichts. Die leichte Weichzeichnung gleicht das weitgehend aus.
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
* Mund als gemalte Bildebenen statt Vektorzeichnung – lohnt sich erst,
  wenn die Mundformen als Bilddateien im Stil der Illustration vorliegen
  (siehe Dateiliste oben: elf Mundformen, freigestellt, jeweils rund
  120 × 90 px bei gleicher Beleuchtung).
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
  verzeichnis, dann `/tools/avatar-build/preview.html` (Szenen),
  `/tools/avatar-build/viseme-test.html` (Mundformen, Lidstellungen, Blick,
  Brauen) und `/tools/avatar-build/mouth-lab.html` (Mund stark vergrößert).
* Mundform ändern: ausschließlich in `Avatar.prototype._mouth`. Die
  Reihenfolge der acht Zeichenschritte nicht vertauschen – sie verhindert
  die Überlagerungen, die es in Version 9 gab.
* Augenbereich ändern: Lidspalte, Iris und Brauen sind in `build_rig.py`
  unter „Vermessene Geometrie“ als Polygone und Saatpunkte hinterlegt.
  Sprite und Retusche müssen immer dieselbe Maske benutzen, sonst entstehen
  wieder Doppelkonturen.
