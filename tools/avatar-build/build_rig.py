#!/usr/bin/env python3
"""
HeTec Smart Advisor – Avatar-Rig-Builder
========================================

Zerlegt die bestehende Beraterinnen-Illustration (v8, als WebP in
advisor-preview/index.html eingebettet) in separat animierbare Ebenen
und schreibt sie nach advisor-preview/avatar/.

Aufruf:
    python3 tools/avatar-build/build_rig.py

Ergebnis:
    advisor-preview/avatar/*.png      Ebenen (zugeschnitten, mit Offset)
    advisor-preview/avatar/rig.js     Geometrie, Pivots, Palette

Die Zerlegung ist deterministisch: gleiche Quelle -> gleiche Ebenen.
Wer die Illustration austauscht, passt die Konstanten im Abschnitt
"Vermessene Geometrie" an und lässt das Skript erneut laufen.
"""
import base64
import json
import os
import re
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PREVIEW = os.path.join(ROOT, 'advisor-preview')
OUT = os.path.join(PREVIEW, 'avatar')
SRC_HTML = os.path.join(PREVIEW, 'backup-v8', 'index.html')


# --------------------------------------------------------------- Quelle laden
def load_source():
    """Holt die eingebettete WebP-Illustration aus der v8-Sicherung."""
    override = os.path.join(OUT, 'source.png')
    if os.path.exists(override):
        return Image.open(override).convert('RGBA')
    html = open(SRC_HTML, encoding='utf-8').read()
    m = re.search(r'data:image/webp;base64,([A-Za-z0-9+/=\s]+?)"', html)
    if not m:
        sys.exit('Keine eingebettete Illustration in %s gefunden.' % SRC_HTML)
    raw = base64.b64decode(re.sub(r'\s', '', m.group(1)))
    os.makedirs(OUT, exist_ok=True)
    img = Image.open(__import__('io').BytesIO(raw)).convert('RGBA')
    img.save(os.path.join(OUT, 'source.png'))
    return img


# ----------------------------------------------- Freistellung reparieren
# Die Freistellung der Illustration hat am ruhenden Arm (im Bild links) einen
# Keil aus dem Oberarm geschnitten: Die Schnittlinie läuft vom Ärmelbund
# schräg in den Arm und wieder zurück. Direkt darunter blieb ein hellblauer
# Rest des alten Hintergrunds stehen. Beides ist ein Fehler der Vorlage, kein
# Fehler der Animation – deshalb wird er hier behoben, bevor zerlegt wird.
#
# Die Außenkontur ist an beiden Enden bekannt: oben die Ecke des Ärmelbunds,
# unten die echte Kante zwischen Arm und Hüfte (Steigung 0,39). Dazwischen
# liegt eine leicht nach außen gewölbte Linie, die tangential in die echte
# Kante übergeht.
REST_ARM = {'p0': (27.5, 434.0), 'p1': (61.5, 538.0), 'bulge': 1.5}


def repair_source(img):
    a = np.array(img).astype(np.float32)
    rgb, al = a[..., :3].copy(), a[..., 3] / 255.0
    h, w = al.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    luma = 0.299 * r + 0.587 * g + 0.114 * b

    # --- Außenkontur als quadratische Bézierkurve
    p0, p1 = np.array(REST_ARM['p0']), np.array(REST_ARM['p1'])
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    ctrl = (p0 + p1) / 2 + 2 * REST_ARM['bulge'] * np.array([-d[1], d[0]])
    t = np.linspace(0, 1, 120)[:, None]
    curve = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * ctrl + t ** 2 * p1
    poly = np.vstack([curve, [[100.0, p1[1]], [100.0, p0[1]]]])
    SS = 8
    big = np.zeros((h * SS, w * SS), np.uint8)
    cv2.fillPoly(big, [np.round(poly * SS).astype(np.int32)], 255)
    inside = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    solid = (inside > 0.5).astype(np.uint8)
    dist_in = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
    reach = cv2.dilate((inside > 0.01).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0

    zone = (xx >= 18) & (xx <= 100) & (yy >= p0[1] - 2) & (yy <= p1[1] + 3)
    lightblue = (al > 0.02) & (b > r + 10) & (luma > 140) & (xx < 70) & (yy > 515)
    skin = (al > 0.99) & (r > b + 25) & (r > 150)
    skin_core = cv2.erode(skin.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    dark = (luma < 110) & (al > 0.05)                   # Schattenecke des Ärmelbunds
    shirt_px = (al > 0.6) & (b > r + 20) & (~lightblue)

    # --- Loch: alles innerhalb der Kontur, was fehlt, hellblau oder Mischpixel ist
    near_blue = cv2.dilate(lightblue.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    hole = zone & reach & ((al < 0.99) | near_blue | (skin & ~skin_core))
    hole &= ~dark & ~shirt_px
    hole = cv2.morphologyEx(hole.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    hole &= zone & reach & ~dark & ~shirt_px
    # echte Kante zwischen Arm und Hüfte bleibt unangetastet
    at_hip = (cv2.dilate(shirt_px.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (yy > 525)
    hole &= ~at_hip

    # --- Randfarbe: echte Außenkante direkt unterhalb des Lochs
    samples = []
    for y in range(int(p1[1]) + 4, int(p1[1]) + 13):
        xs = np.where(skin_core[y, 40:110])[0]
        if len(xs):
            x0 = 40 + int(xs[0])
            samples.append(rgb[y, x0 + 1:x0 + 5])
    rimcol = np.median(np.vstack(samples), axis=0)
    rim = hole & (dist_in >= 0.5) & (dist_in <= 5.0) & (yy > p0[1] + 12)

    # --- Membran: Farbe zwischen Rand und echter Haut glatt interpolieren
    known = (skin_core & ~hole) | rim
    val = rgb.copy()
    val[rim] = rimcol
    val[hole & ~rim] = rimcol
    free = hole & ~rim
    y0, y1, x0, x1 = int(p0[1]) - 6, int(p1[1]) + 8, 14, 104
    V = val[y0:y1, x0:x1].copy()
    K = (known | free)[y0:y1, x0:x1].astype(np.float32)
    Fm = free[y0:y1, x0:x1]
    for _ in range(4000):
        VK = V * K[..., None]
        num = np.zeros_like(V)
        den = np.zeros(K.shape, np.float32)
        for sy, sx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            num += np.roll(VK, (sy, sx), (0, 1))
            den += np.roll(K, (sy, sx), (0, 1))
        V[Fm] = (num / np.maximum(den, 1e-6)[..., None])[Fm]
    rgb[y0:y1, x0:x1][hole[y0:y1, x0:x1]] = V[hole[y0:y1, x0:x1]]
    al = np.where(hole, np.maximum(inside, np.where(skin, al, 0.0)), al)
    al = np.where(zone & reach & dark, np.maximum(al, inside), al)

    # --- Rest des alten Hintergrunds neben der Hüfte entfernen
    left = (~hole) & (inside < 0.5) & (xx < 72) & (yy > 515) & ~(r > b + 25)
    band = left & (cv2.dilate(lightblue.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0)
    light = np.array([170.0, 213.0, 254.0])
    m = np.clip((luma - 60.0) / 140.0, 0, 1)
    m = np.where(m > 0.85, 1.0, m)
    clean = (rgb - m[..., None] * light) / np.maximum(1 - m, 0.15)[..., None]
    rgb = np.where(band[..., None], np.clip(clean, 0, 255), rgb)
    al = np.where(band, al * (1 - m), al)

    out = np.dstack([np.clip(rgb, 0, 255), np.clip(al, 0, 1) * 255]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


src = repair_source(load_source())
src.save(os.path.join(OUT, 'still.webp'), quality=92, method=6)
W, H = src.size
A = np.array(src).astype(np.uint8)
alpha = A[..., 3].astype(np.float32) / 255.0
RGB = A[..., :3].astype(np.float32)
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------- Vermessene Geometrie
HEAD_CUT = [(0, 264), (50, 263), (78, 259), (100, 253), (122, 263), (145, 275),
            (162, 285), (176, 289), (190, 282), (205, 269), (221, 257),
            (242, 243), (W - 1, 238)]
ELBOW = (268.0, 478.0)
WRIST = (328.0, 314.0)
NECK = (176.0, 292.0)
SHOULDER_R = (300.0, 300.0)      # Ansatz des erhobenen Arms (nur informativ)

FACE = {
    # Lidspalte (sichtbares Auge) als Polygon, an der Illustration vermessen
    'eyeL': {'c': [128.5, 137.0], 'r': [22.0, 15.0], 'rot': 8.0,
             'iris': [127.5, 137.0, 11.5], 'lidTop': 126.0, 'lidBottom': 150.0,
             'aperture': [(111, 139), (115, 132), (122, 127), (131, 126), (139, 129),
                          (146, 134), (148, 139), (144, 145), (136, 150), (127, 150),
                          (118, 146)],
             'browSeed': [128, 103], 'browBox': [104, 156, 88, 122]},
    'eyeR': {'c': [188.0, 120.0], 'r': [17.5, 16.0], 'rot': 14.0,
             'iris': [187.5, 120.5, 11.0], 'lidTop': 106.0, 'lidBottom': 132.0,
             'aperture': [(175, 117), (179, 110), (186, 106), (193, 107), (198, 112),
                          (201, 118), (198, 126), (191, 132), (183, 131), (177, 124)],
             'browSeed': [185, 92], 'browBox': [160, 204, 78, 110]},
    'mouth': {'c': [167.0, 181.4], 'rot': -12.4, 'w': 54.5,
              'poly': [(134, 183), (139, 174), (148, 167), (161, 163), (175, 161),
                       (187, 162), (196, 165), (202, 171), (203, 179), (197, 190),
                       (187, 197), (172, 201), (156, 199), (142, 192)]},
}

PALETTE = {
    'skin': '#fcc197', 'skinShade': '#f5a980', 'lipEdge': '#dc8764',
    'lipLower': '#c6694a', 'lipUpper': '#8e513c', 'inner': '#380e07',
    'teeth': '#f8efe9', 'teethShade': '#e2cdc0', 'tongue': '#b4564e',
}


# ---------------------------------------------------------------- Hilfsmittel
def poly_mask(points, feather=0.0):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon(points, fill=255)
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(feather))
    return np.array(m).astype(np.float32) / 255.0


def ellipse_mask(box, feather=0.0, rot=0.0):
    m = Image.new('L', (W, H), 0)
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    tmp = Image.new('L', (w * 3, h * 3), 0)
    ImageDraw.Draw(tmp).ellipse((w, h, 2 * w, 2 * h), fill=255)
    if rot:
        tmp = tmp.rotate(rot, resample=Image.BICUBIC, center=(w * 1.5, h * 1.5))
    m.paste(tmp.crop((w, h, 2 * w, 2 * h)), (x0, y0))
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(feather))
    return np.array(m).astype(np.float32) / 255.0


def band_below(curve, feather=3.0):
    xs = np.array([p[0] for p in curve], np.float32)
    ys = np.array([p[1] for p in curve], np.float32)
    col = np.interp(np.arange(W), xs, ys).astype(np.float32)
    yy = np.arange(H)[:, None].astype(np.float32)
    return np.clip((yy - col[None, :]) / max(feather, 1e-3) + 0.5, 0, 1)


def inpaint(rgb_u8, mask01, radius=8):
    m = (np.clip(mask01, 0, 1) > 0.35).astype(np.uint8) * 255
    bgr = cv2.cvtColor(rgb_u8, cv2.COLOR_RGB2BGR)
    out = cv2.inpaint(bgr, m, radius, cv2.INPAINT_TELEA)
    return cv2.cvtColor(out, cv2.COLOR_BGR2RGB).astype(np.float32)


meta = {'source': {'w': W, 'h': H}, 'layers': {},
        'pivots': {'neck': list(NECK), 'elbow': list(ELBOW), 'wrist': list(WRIST),
                   'shoulder': list(SHOULDER_R)},
        'face': FACE, 'palette': PALETTE}


def emit(name, rgba_f, pad=2):
    a = rgba_f[..., 3]
    ys, xs = np.nonzero(a > 2)
    if len(xs) == 0:
        sys.exit('leere Ebene: ' + name)
    x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + 1 + pad)
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + 1 + pad)
    sub = np.clip(rgba_f[y0:y1, x0:x1], 0, 255).astype(np.uint8)
    Image.fromarray(sub).save(os.path.join(OUT, name + '.png'), optimize=True)
    meta['layers'][name] = {'file': name + '.png', 'x': int(x0), 'y': int(y0),
                            'w': int(sub.shape[1]), 'h': int(sub.shape[0])}


# ------------------------------------------------------------- Kopf vs. Torso
below = band_below(HEAD_CUT, 2.4)
above = 1.0 - below

def pushpull(valid):
    """Farbfeld, das ausschließlich aus valid-Pixeln in die Umgebung diffundiert."""
    fill = RGB * valid[..., None]
    wgt = valid.astype(np.float32).copy()
    for sigma in (1.5, 3, 6, 12, 24):
        bf = cv2.GaussianBlur(fill, (0, 0), sigma)
        bw = cv2.GaussianBlur(wgt, (0, 0), sigma)
        todo = (wgt < 0.5) & (bw > 2e-4)
        if todo.any():
            fill[todo] = (bf / np.maximum(bw, 1e-6)[..., None])[todo]
            wgt[todo] = 1.0
    return fill


# ------------------------------------------------------ erhobener Arm
# Der Unterarm liegt NEBEN dem Oberkörper vor transparentem Hintergrund; der
# Oberarm steckt im Ärmel. Es muss also nichts hinter dem Arm rekonstruiert
# werden – frühere Versionen taten das und hinterließen dabei einen
# verschmierten Rest im Torso. Jetzt gilt: Arm = Hautfläche samt Schatten-
# und Lichtkante, Torso = alles Übrige, sauber getrennt, ohne Überlappung.
r, g, b = RGB[..., 0], RGB[..., 1], RGB[..., 2]
skin = ((alpha > 0.45) & (r > 150) & (r > g + 16) & (g > b - 4) &
        (r - b > 22) & (r - b < 130)).astype(np.uint8)
region = np.zeros_like(skin)
region[236:566, 236:W] = 1
cand = cv2.morphologyEx((skin * region).astype(np.uint8), cv2.MORPH_CLOSE,
                        np.ones((5, 5), np.uint8))
_, lab = cv2.connectedComponents(cand)
arm_core = (lab == lab[292, 392]).astype(np.uint8)
arm_core = cv2.morphologyEx(arm_core, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

shirt = ((alpha > 0.5) & (b > r + 40) & (b > g + 10) & (r < 140))
shirt = cv2.morphologyEx(shirt.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0

# Arm inklusive dunkler Schattenkante und heller Lichtkante am Ellbogen
luma0 = RGB[..., 0] * 0.3 + RGB[..., 1] * 0.59 + RGB[..., 2] * 0.11
aura = (b > r + 10) & (luma0 > 140)                 # blasser, bläulicher Lichthof
arm_full = ((cv2.dilate(arm_core, np.ones((13, 13), np.uint8)) > 0) & (alpha > 0.04) &
            (~shirt) & (~aura))
arm_full &= (below > 0.5)
yy_, xx_ = np.mgrid[0:H, 0:W]

# Reste der Freistellung an Ellbogen und Unterarm: Der alte Hintergrund hat
# unter dem Ellbogen einen weißen Saum und ein paar dunkle Tupfer hinterlassen.
# Sie gehören nicht zum Arm und würden beim Drehen über dem Shirt auffallen.
lower = (yy_ > 370) & (xx_ < 300)
whitish = (np.minimum(np.minimum(r, g), b) > 195) & (r - b < 48)
at_shirt = cv2.dilate(shirt.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
junk = arm_full & lower & (whitish | (b > r + 5)) & (~at_shirt)
junk = (cv2.dilate(junk.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & lower & \
       ((r - b < 62) | (luma0 < 120)) & (~at_shirt)
arm_full &= ~junk
arm_full &= ~(at_shirt & whitish & lower)

# Berührungskante zum Ärmel: Dort sind die Pixel der Vorlage eine Mischung aus
# Haut und Shirt. Bisher gehörten sie zu keiner Ebene – zwischen Arm und Ärmel
# blieb deshalb ein heller Spalt. Jetzt bekommt der Arm sie mit reiner
# Hautfarbe und dem Hautanteil als Deckkraft; der Torso läuft darunter durch.
touch = arm_full & at_shirt
arm_full &= ~touch
n_, lab2 = cv2.connectedComponents(arm_full.astype(np.uint8))
arm_full = (lab2 == lab2[292, 392])
touch &= cv2.dilate(arm_full.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
arm_all = arm_full | touch
skin_fill = pushpull(cv2.erode(arm_full.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
shirt_fill = pushpull(shirt)
axis = skin_fill - shirt_fill
cover = np.clip(((RGB - shirt_fill) * axis).sum(-1) / np.maximum((axis * axis).sum(-1), 1.0), 0, 1)
# nur echte Haut-Shirt-Mischungen; alles andere (Reste des Lichthofs) entfällt
off_axis = np.sqrt((((RGB - shirt_fill) - cover[..., None] * axis) ** 2).sum(-1))
cover = np.where(off_axis > 55, 0.0, cover)
arm_a = np.clip(cv2.GaussianBlur(arm_all.astype(np.float32), (0, 0), 0.6), 0, 1)
arm_a = np.where(arm_full, np.maximum(arm_a, 0.0), 0.0)
arm_a = np.where(cv2.erode(arm_all.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, 1.0, arm_a)
# Wo die Maske durch deckendes Material schneidet (entfernter Lichthof), gibt
# es keine weiche Kante aus der Vorlage – dort wird sie erzeugt.
cut = cv2.dilate(((alpha > 0.5) & (~arm_all)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
soft = np.clip((cv2.GaussianBlur(arm_all.astype(np.float32), (0, 0), 0.9) - 0.5) * 2.0, 0, 1)
arm_a = np.where(cut, np.minimum(arm_a, soft), arm_a)
arm_a = np.where(arm_full, arm_a * alpha, 0.0)
arm_a = np.where(touch, cover, arm_a)
# einzelne abgesprengte Pixel entfernen
n_a, lab_a, st_a, _ = cv2.connectedComponentsWithStats((arm_a > 0.2).astype(np.uint8))
main_a = lab_a == (1 + int(np.argmax(st_a[1:, cv2.CC_STAT_AREA])))
arm_a = np.where(cv2.dilate(main_a.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, arm_a, 0.0)
arm_rgb = np.where(touch[..., None], skin_fill, RGB)
emit('arm', np.dstack([arm_rgb, arm_a * 255]))

# --------------------------------------------------------------------- Torso
torso_a = alpha * below
near = cv2.dilate(arm_core, np.ones((27, 27), np.uint8)) > 0
near_wide = (cv2.dilate(arm_core, np.ones((81, 81), np.uint8)) > 0) & (xx_ > 258)
# Der dunkle Schatten in der Ärmelöffnung gehört zum Ärmel, nicht zum Arm.
shade = ((alpha > 0.5) & (luma0 < 60) & (~shirt) & (arm_a < 0.3) & lower &
         (cv2.dilate(shirt.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0))
torso_a[(near | near_wide) & (~shirt) & (~shade)] = 0.0   # Hautreste, Lichthof, Glanzkante
torso_a[arm_all & (~shade)] = 0.0

# Kante säubern: Einzelpixel und dünne Stege entfernen
zone = near | near_wide
solid = (torso_a > 0.45).astype(np.uint8)
opened = cv2.morphologyEx(solid, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
n_c, lab_c, st_c, _ = cv2.connectedComponentsWithStats(opened)
big = lab_c == (1 + int(np.argmax(st_c[1:, cv2.CC_STAT_AREA])))
torso_a = np.where(zone & (~big), 0.0, torso_a)

# Ärmelkante hinter dem Arm: durchlaufende, leicht gewölbte Kante statt der
# Kontur des Arms, damit beim Wegdrehen keine Einbuchtung sichtbar wird.
SLEEVE_Y0, SLEEVE_Y1 = 430, 545


def torso_right(y):
    xs = np.nonzero(big[y, 200:300])[0]
    return float(xs.max() + 200) if len(xs) else 238.0


xa, xb = torso_right(SLEEVE_Y0), torso_right(SLEEVE_Y1)
band = np.zeros((H, W), bool)
under_lim = np.full(H, 1e9, np.float32)               # rechte Grenze der Unterlage je Zeile
under_lim[SLEEVE_Y0:] = -1.0
for y in range(SLEEVE_Y0, SLEEVE_Y1 + 1):
    t_ = (y - SLEEVE_Y0) / float(SLEEVE_Y1 - SLEEVE_Y0)
    xe = xa + (xb - xa) * t_ + 3.0 * np.sin(np.pi * t_)
    if y < SLEEVE_Y0 + 14:                            # Unterlage läuft weich in die Ärmelkante aus
        under_lim[y] = xe + 4.0 * (1.0 - (y - SLEEVE_Y0) / 14.0)
    x0 = int(min(torso_right(y), xe)) - 3
    band[y, max(200, x0):int(round(xe)) + 1] = True
    torso_a[y, int(round(xe)) + 1:300] = 0.0          # nichts ragt über die Kante hinaus
shirt_src = shirt & big & (xx_ > 215) & (yy_ > 410) & (yy_ < 560) & (luma0 > 38)
sleeve_rgb = cv2.GaussianBlur(pushpull(shirt_src), (0, 0), 1.6)
fillpix = band & (~(shirt & big))
torso_rgb0 = np.where(fillpix[..., None], sleeve_rgb, RGB)
torso_a = np.where(band, 1.0, torso_a)
zone = zone | band
# kleine Löcher in Kantennähe schließen
closed = cv2.morphologyEx((torso_a > 0.45).astype(np.uint8), cv2.MORPH_CLOSE,
                          np.ones((7, 7), np.uint8)) > 0
holes = closed & (torso_a <= 0.45) & zone & (xx_ < 262)
torso_rgb0 = np.where(holes[..., None], sleeve_rgb, torso_rgb0)
# auch halbtransparente Stellen im Inneren schließen (weicher Rand der Vorlage)
torso_a = np.where(closed & zone & (xx_ < 262), 1.0, torso_a)
# Oberhalb der Ärmelkante läuft der Torso 4 px unter den Arm, damit an der
# Berührungskante nie der Hintergrund durchscheint.
under = (touch | (arm_a > 0.5)) & \
        (cv2.dilate((shirt & big).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & \
        (xx_ <= under_lim[:, None]) & (torso_a < 0.99)
solid_u = ((torso_a > 0.45) | under).astype(np.uint8)
under |= (cv2.morphologyEx(solid_u, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0) & \
         (solid_u == 0) & (cv2.dilate(under.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
torso_rgb0 = np.where(under[..., None], cv2.GaussianBlur(shirt_fill, (0, 0), 1.2), torso_rgb0)
torso_a = np.where(under, 1.0, torso_a)
zone = zone | under
edge = cv2.GaussianBlur((torso_a > 0.45).astype(np.float32), (0, 0), 0.9)
torso_a = np.where(zone, np.minimum(torso_a, np.clip(edge * 2 - 0.5, 0, 1)), torso_a)
# Halsansatz hinter dem Kopf auffüllen (damit Kopfbewegung keine Lücke zeigt)
reco = ((above > 0.03) & (alpha > 0.35) &
        (band_below([(x, y - 34) for x, y in HEAD_CUT], 1.0) > 0.5)).astype(np.float32)
torso_rgb = inpaint(np.clip(RGB, 0, 255).astype(np.uint8), reco, 8)
torso_rgb = np.where((reco > 0.5)[..., None], cv2.GaussianBlur(torso_rgb, (0, 0), 1.3), torso_rgb0)
torso_a = np.clip(np.maximum(torso_a, reco * alpha), 0, 1)
emit('torso', np.dstack([torso_rgb, torso_a * 255]))

# ---------------------------------------------------------------- Gesichtsteile
head_alpha = alpha * above
luma = RGB[..., 0] * 0.3 + RGB[..., 1] * 0.59 + RGB[..., 2] * 0.11
local = cv2.GaussianBlur(luma, (0, 0), 11)
darker = local - luma                      # >0: dunkler als die Umgebung
brighter = luma - local


def soften(mask01, grow=0, sigma=0.8):
    m = (np.clip(mask01, 0, 1) > 0.5).astype(np.uint8)
    if grow > 0:
        m = cv2.dilate(m, np.ones((grow * 2 + 1, grow * 2 + 1), np.uint8))
    return np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), sigma), 0, 1)


def component(mask, seed, box):
    """Zusammenhängende Fläche um einen Saatpunkt, begrenzt auf eine Box."""
    x0, x1, y0, y1 = box
    reg = np.zeros(mask.shape, np.uint8)
    reg[y0:y1, x0:x1] = 1
    m = cv2.morphologyEx((mask & (reg > 0)).astype(np.uint8), cv2.MORPH_CLOSE,
                         np.ones((3, 3), np.uint8))
    _, lab = cv2.connectedComponents(m)
    k = lab[seed[1], seed[0]]
    if k == 0:                              # Saatpunkt nicht getroffen: Umgebung prüfen
        near = lab[seed[1] - 2:seed[1] + 3, seed[0] - 2:seed[0] + 3]
        k = near.max()
    return (lab == k) & (k > 0)


def fill_holes(m):
    m8 = (m > 0).astype(np.uint8)
    h, w = m8.shape
    ff = m8.copy()
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, mask, (0, 0), 1)
    return ((m8 == 1) | (ff == 0))


def diffuse(valid, target):
    """Füllt target mit Farbe, die ausschließlich aus valid-Pixeln stammt."""
    fill = RGB * valid[..., None]
    wgt = valid.astype(np.float32).copy()
    for sigma in (1.5, 3, 6, 12, 24, 48):
        bf = cv2.GaussianBlur(fill, (0, 0), sigma)
        bw = cv2.GaussianBlur(wgt, (0, 0), sigma)
        todo = (wgt < 0.5) & (bw > 2e-4)
        if not todo.any():
            continue
        fill[todo] = (bf / np.maximum(bw, 1e-6)[..., None])[todo]
        wgt[todo] = 1.0
    out = RGB.copy()
    t = np.clip(target, 0, 1)[..., None]
    return out * (1 - t) + cv2.GaussianBlur(fill, (0, 0), 1.0) * t


# --------------------------------------------------------------------- Brauen
brow_sel = {}
# Enge Polygone: Die frühere Suche über eine Box nahm eine Haarsträhne (links)
# sowie Haar und die Oberlidkante des rechten Auges (rechts) mit in die
# Brauen-Ebene – beim Brauenheben bewegten sich diese Teile sichtbar mit.
BROW_POLY = {
    'l': [(110, 106), (116, 101), (126, 98), (137, 96), (146, 97), (146, 106),
          (136, 108), (126, 111), (117, 114), (110, 116)],
    'r': [(167, 94), (174, 87), (184, 82), (191, 82), (192, 90), (186, 92),
          (178, 96), (173, 101), (167, 100)],
}
for side, key in (('l', 'eyeL'), ('r', 'eyeR')):
    pm = poly_mask(BROW_POLY[side], 0.0) > 0.5
    raw = (darker > 30) & pm & (alpha > 0.5)
    raw = cv2.morphologyEx(raw.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n_b, lab_b, st_b, _ = cv2.connectedComponentsWithStats(raw)
    raw = lab_b == (1 + int(np.argmax(st_b[1:, cv2.CC_STAT_AREA])))
    brow_sel[side] = soften(raw.astype(np.float32), grow=1, sigma=0.9) * \
        np.clip(cv2.GaussianBlur(cv2.dilate(pm.astype(np.uint8), np.ones((5, 5), np.uint8))
                                 .astype(np.float32), (0, 0), 0.8), 0, 1)

# ----------------------------------------------------------------- Augen
ap = {}
for side, key in (('l', 'eyeL'), ('r', 'eyeR')):
    ap[side] = poly_mask(FACE[key]['aperture'], 0.8)

iris_sel, sclera_src = {}, {}
for side, key in (('l', 'eyeL'), ('r', 'eyeR')):
    cx, cy, rad = FACE[key]['iris']
    disc = ellipse_mask((cx - rad, cy - rad, cx + rad, cy + rad), 0.0)
    inner = poly_mask(FACE[key]['aperture'], 0.0)
    inner = cv2.erode(inner.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    sel = ((disc > 0.5) & (inner > 0.5))
    iris_sel[side] = soften(sel.astype(np.float32), grow=0, sigma=0.65)
    # Augenweiß: helle Pixel innerhalb der Lidspalte, außerhalb der Iris
    sclera_src[side] = ((inner > 0.5) & (disc < 0.5) & (luma > 168))

# ------------------------------------------------------------------ Mund
mouth_poly = poly_mask(FACE['mouth']['poly'], 0.0)
sat = RGB.max(2) - RGB.min(2)
# Nur Lippen, Zähne und Mundhöhle – keine Wangen-, Kinn- oder Nasenschattierung.
lips = (RGB[..., 0] - RGB[..., 2] > 96) & (luma < 196)
teeth = (luma > 198) & (sat < 58)
cave = (luma < 96)
mouth_raw = (mouth_poly > 0.5) & (lips | teeth | cave)
mouth_raw = cv2.morphologyEx(mouth_raw.astype(np.uint8), cv2.MORPH_CLOSE,
                             np.ones((5, 5), np.uint8))
lab_n, lab_m = cv2.connectedComponents(mouth_raw)
keep = lab_m[181, 169] if lab_m[181, 169] > 0 else lab_m[178, 170]
mouth_raw = fill_holes(lab_m == keep) & (mouth_poly > 0.4)
# Lippenschatten unterhalb der Unterlippe gehört zur Lippe, nicht zum Kinn
mr = mouth_raw.astype(np.uint8)
for dy_ in (1, 2, 3):
    mr[dy_:, :] |= mouth_raw[:-dy_, :].astype(np.uint8)
mouth_raw = mr > 0
m_mouth = soften(mouth_raw.astype(np.float32), grow=2, sigma=1.2)

# ------------------------------------------------------------ Oberlid-Rig
# Wie beim Mund: Die Originalwimper (Oberlidkante) wird als eigener Bildteil
# freigestellt und wandert beim Blinzeln spaltenweise nach unten bis zur
# Unterlidkante. Die Augenwinkel haben Lidspaltenhöhe 0 und bleiben fest.
lash_sel = {}
for side, key in (('l', 'eyeL'), ('r', 'eyeR')):
    pts = FACE[key]['aperture']
    apm = poly_mask(pts, 0.0) > 0.5
    cxm = sum(q[0] for q in pts) / len(pts)
    cym = sum(q[1] for q in pts) / len(pts)
    grown_m = poly_mask([(cxm + (q[0] - cxm) * 1.45, cym + (q[1] - cym) * 1.40)
                         for q in pts], 0.0) > 0.5
    cols_ = np.nonzero(apm.any(0))[0]
    ax0, ax1 = int(cols_.min()), int(cols_.max())
    top_ = np.zeros(W, np.float32)
    bot_ = np.zeros(W, np.float32)
    for x in range(ax0, ax1 + 1):
        ys_ = np.nonzero(apm[:, x])[0]
        top_[x], bot_[x] = ys_.min(), ys_.max() + 1
    top_[:ax0] = top_[ax0] + 2
    top_[ax1 + 1:] = top_[ax1] + 2
    yyb = np.arange(H)[:, None]
    inner = cv2.erode(apm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    xxb = np.arange(W)[None, :]
    lash = (grown_m & (luma < 128) & (alpha > 0.5) & (xxb <= ax1 + 3) & (xxb >= ax0 - 14) &
            (yyb <= top_[None, :] + 3.2) &
            (brow_sel['l'] < 0.05) & (brow_sel['r'] < 0.05))
    lash = cv2.morphologyEx(lash.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n_l, lab_l, st_l, _ = cv2.connectedComponentsWithStats(lash)
    keep_l = [i for i in range(1, n_l) if st_l[i, cv2.CC_STAT_AREA] >= 6]
    lash = np.isin(lab_l, keep_l)
    lash_sel[side] = soften(lash.astype(np.float32), grow=1, sigma=0.8)
    g_ = np.zeros(W, np.float32)
    g_[ax0:ax1 + 1] = bot_[ax0:ax1 + 1] - top_[ax0:ax1 + 1]
    g_ = cv2.GaussianBlur(g_.reshape(1, -1), (0, 0), 1.2).reshape(-1)
    t_s = top_.copy()
    t_s[ax0:ax1 + 1] = cv2.GaussianBlur(top_[ax0:ax1 + 1].reshape(1, -1), (0, 0), 1.0).reshape(-1)
    FACE[key]['lid'] = {'x0': ax0, 'x1': ax1,
                        'top': [round(float(v), 2) for v in t_s[ax0:ax1 + 1]],
                        'gap': [round(float(v), 2) for v in g_[ax0:ax1 + 1]]}

# ------------------------------------------------- Kopfbasis rekonstruieren
# Nur Brauen, Iris und Mund werden ersetzt – alles andere bleibt im Original.
skin_valid = ((alpha > 0.5) & (above > 0.5) &
              (RGB[..., 0] > 185) & (RGB[..., 0] > RGB[..., 1] + 20) &
              (RGB[..., 1] > RGB[..., 2]) & (RGB[..., 0] - RGB[..., 2] > 30) &
              (brow_sel['l'] < 0.05) & (brow_sel['r'] < 0.05) & (m_mouth < 0.05) &
              (lash_sel['l'] < 0.05) & (lash_sel['r'] < 0.05))
base_rgb = diffuse(skin_valid,
                   np.clip(brow_sel['l'] + brow_sel['r'] + m_mouth +
                           lash_sel['l'] + lash_sel['r'], 0, 1))

# Augenweiß getrennt rekonstruieren (sonst zieht Hautton in die Lidspalte)
for side in ('l', 'r'):
    tmp = diffuse(sclera_src[side], iris_sel[side])
    base_rgb = np.where((iris_sel[side] > 0.02)[..., None], tmp, base_rgb)

emit('head_base', np.dstack([base_rgb, head_alpha * 255]))

# ------------------------------------------------------------- Einzelteile
for side in ('l', 'r'):
    emit('brow_' + side, np.dstack([RGB, head_alpha * brow_sel[side] * 255]))
    emit('iris_' + side, np.dstack([RGB, head_alpha * iris_sel[side] * 255]))
    emit('lash_' + side, np.dstack([RGB, head_alpha * lash_sel[side] * 255]))

# Kennwerte für das vektoriell gezeichnete geschlossene Lid: gemessene
# Hauttöne ober- und unterhalb der Lidspalte sowie die Wimpernfarbe.
def mean_rgb(mask):
    n = mask.sum()
    if n < 4:
        return [230, 190, 160]
    return [int(round(float(RGB[..., k][mask].mean()))) for k in range(3)]


for side, key in (('l', 'eyeL'), ('r', 'eyeR')):
    pts = FACE[key]['aperture']
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    apx0, apx1, apy0, apy1 = min(xs), max(xs), min(ys), max(ys)
    apm = poly_mask(pts, 0.0) > 0.5
    cxm2 = sum(q[0] for q in pts) / len(pts)
    cym2 = sum(q[1] for q in pts) / len(pts)
    skin_near = (alpha > 0.5) & (~apm) & (darker < 16) & \
                (brow_sel['l'] < 0.05) & (brow_sel['r'] < 0.05) & \
                (RGB[..., 0] > 190) & (RGB[..., 0] - RGB[..., 2] > 28)
    topband = np.zeros((H, W), bool)
    topband[max(0, apy0 - 9):apy0 - 1, apx0 + 3:apx1 - 3] = True
    botband = np.zeros((H, W), bool)
    botband[apy1 + 1:apy1 + 9, apx0 + 3:apx1 - 3] = True
    lashband = np.zeros((H, W), bool)
    lashband[max(0, apy0 - 3):int(apy0 + (apy1 - apy0) * 0.4), apx0:apx1] = True
    lashpix = lashband & (darker > 30) & (alpha > 0.5)

    topband2 = np.zeros((H, W), bool)
    topband2[max(0, apy0 - 8):apy0 - 2, apx0 + 4:apx1 - 4] = True

    def med_rgb(mask):
        if mask.sum() < 4:
            return [248, 196, 160]
        return [int(round(float(np.median(RGB[..., k][mask])))) for k in range(3)]

    def ring_rgb(d0, d1, bottom=False):
        # Hautton der retuschierten Basis unmittelbar an der Lidspalte
        vals = []
        for x in range(apx0 + 4, apx1 - 3):
            col = np.nonzero(apm[:, x])[0]
            if not len(col):
                continue
            ref = (col.max() if bottom else col.min())
            for y in range(ref + d0, ref + d1 + 1):
                px_ = base_rgb[y, x]
                if px_[0] * 0.3 + px_[1] * 0.59 + px_[2] * 0.11 > 172:
                    vals.append(px_)
        if len(vals) < 4:
            return [250, 196, 158]
        v = np.median(np.array(vals), axis=0)
        return [int(round(float(c))) for c in v]

    def band_rgb(sd):
        # Farbe der retuschierten Wimpernzone – genau dort setzt die Lidfläche an
        sel = (lash_sel[sd] > 0.8) & (iris_sel[sd] < 0.01)
        v = np.median(base_rgb[sel], axis=0)
        return [int(round(float(c))) for c in v]

    # Lidhaut als Bildteil: die Hauttöne der (retuschierten) Umgebung werden in
    # die Lidspalte hinein fortgesetzt. Dadurch passt die Fläche per Konstruktion
    # nahtlos zur Umgebung – gemessene Einzelfarben taten das nicht.
    bl_ = base_rgb[..., 0] * 0.3 + base_rgb[..., 1] * 0.59 + base_rgb[..., 2] * 0.11
    ring_o = poly_mask([(cxm2 + (q[0] - cxm2) * 1.7, cym2 + (q[1] - cym2) * 1.9)
                        for q in pts], 0.0) > 0.5
    hole = cv2.dilate(apm.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    hole[:, :] |= False
    valid_ = ring_o & (~apm) & (bl_ > 176) & (alpha > 0.5) & \
        (base_rgb[..., 0] - base_rgb[..., 2] > 28)
    fill_ = base_rgb * valid_[..., None]
    wgt_ = valid_.astype(np.float32).copy()
    for sg_ in (1.5, 3, 6, 12, 24):
        bf_ = cv2.GaussianBlur(fill_, (0, 0), sg_)
        bw_ = cv2.GaussianBlur(wgt_, (0, 0), sg_)
        todo_ = (wgt_ < 0.5) & (bw_ > 2e-4)
        if todo_.any():
            fill_[todo_] = (bf_ / np.maximum(bw_, 1e-6)[..., None])[todo_]
            wgt_[todo_] = 1.0
    lid_rgb = cv2.GaussianBlur(fill_, (0, 0), 1.5)
    lid_alpha = np.clip(cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 0.8), 0, 1)
    emit('lidskin_' + side, np.dstack([lid_rgb, lid_alpha * 255]))

    corner_l = min(pts, key=lambda q: q[0])
    corner_r = max(pts, key=lambda q: q[0])
    FACE[key].update({
        'apTop': int(apy0), 'apBottom': int(apy1),
        'apLeft': [int(corner_l[0]), int(corner_l[1])],
        'apRight': [int(corner_r[0]), int(corner_r[1])],
        'lidColTop': band_rgb(side),
        'lidColBot': [int(round(0.6 * a_ + 0.4 * b_)) for a_, b_ in
                      zip(band_rgb(side), ring_rgb(+3, +6, bottom=True))],
        'lashCol': mean_rgb(lashpix) if lashpix.sum() > 8 else [58, 36, 28],
    })

# ------------------------------------------------------------- Mund-Rig
# Der Mund bleibt die ORIGINALZEICHNUNG. Er wird in zwei Bildteile getrennt:
#   mouth_upper  Oberlippe, Zähne, Mundhöhle – steht fest
#   mouth_lower  Unterlippe – wandert spaltenweise nach oben und schließt
#                dabei exakt die Öffnung (Verschiebung je Spalte = Öffnungshöhe).
# Die Mundwinkel haben Öffnungshöhe 0 und bleiben dadurch unverrückt.
sat_ = RGB.max(2) - RGB.min(2)
inside = m_mouth > 0.5
opening = inside & (((luma > 198) & (sat_ < 58)) | (luma < 72))     # Zähne oder Höhle
opening = cv2.morphologyEx(opening.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
n_o, lab_o, st_o, _ = cv2.connectedComponentsWithStats(opening)
opening = lab_o == (1 + int(np.argmax(st_o[1:, cv2.CC_STAT_AREA])))
cols = np.nonzero(opening.any(0))[0]
mx0, mx1 = int(cols.min()), int(cols.max())
top = np.zeros(W, np.float32)
bot = np.zeros(W, np.float32)
for x in range(mx0, mx1 + 1):
    ys_ = np.nonzero(opening[:, x])[0]
    top[x], bot[x] = ys_.min(), ys_.max() + 1          # bot = erste Zeile der Unterlippe
gap = np.zeros(W, np.float32)
gap[mx0:mx1 + 1] = bot[mx0:mx1 + 1] - top[mx0:mx1 + 1]
# glätten, an den Enden auf 0 auslaufen lassen
gs = cv2.GaussianBlur(gap.reshape(1, -1), (0, 0), 1.6).reshape(-1)
gs = np.minimum(gs, gap + 0.6)
bs = bot.copy()
bs[mx0:mx1 + 1] = cv2.GaussianBlur(bot[mx0:mx1 + 1].reshape(1, -1), (0, 0), 1.0).reshape(-1)
yy2 = np.arange(H)[:, None].astype(np.float32)
split = np.full(W, 1e6, np.float32)
split[mx0:mx1 + 1] = bs[mx0:mx1 + 1]
lower_sel = np.clip(yy2 - split[None, :] + 0.5, 0, 1)                # 1 = Unterlippe
emit('mouth_upper', np.dstack([RGB, head_alpha * m_mouth * (1 - lower_sel) * 255]))
emit('mouth_lower', np.dstack([RGB, head_alpha * m_mouth * lower_sel * 255]))
cav = opening & (luma < 72)
FACE['mouth']['rig'] = {
    'x0': mx0, 'x1': mx1,
    'gap': [round(float(v), 2) for v in gs[mx0:mx1 + 1]],
    'split': [round(float(v), 2) for v in bs[mx0:mx1 + 1]],
    'cavity': [int(round(float(RGB[..., k][cav].mean()))) for k in range(3)],
}

# ----------------------------------------------------------------- schreiben
js = ('/* Automatisch erzeugt von tools/avatar-build/build_rig.py – nicht von Hand '
      'ändern. */\nwindow.HETEC_AVATAR_RIG = ' + json.dumps(meta, indent=1) + ';\n')
open(os.path.join(OUT, 'rig.js'), 'w', encoding='utf-8').write(js)
print('Ebenen geschrieben nach', OUT)
for k, v in meta['layers'].items():
    print('  %-10s %4dx%-4d @ %3d,%-3d' % (k, v['w'], v['h'], v['x'], v['y']))
