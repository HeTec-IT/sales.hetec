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


src = load_source()
W, H = src.size
A = np.array(src).astype(np.uint8)
alpha = A[..., 3].astype(np.float32) / 255.0
RGB = A[..., :3].astype(np.float32)
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------- Vermessene Geometrie
HEAD_CUT = [(0, 264), (50, 263), (78, 259), (100, 253), (122, 263), (145, 275),
            (162, 285), (176, 289), (190, 282), (205, 269), (221, 257),
            (242, 243), (W - 1, 238)]
ELBOW = (262.0, 496.0)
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

# ----------------------------------------------- erhobener Arm per Hautfarbe
r, g, b = RGB[..., 0], RGB[..., 1], RGB[..., 2]
skin = ((alpha > 0.45) & (r > 150) & (r > g + 16) & (g > b - 4) &
        (r - b > 22) & (r - b < 130)).astype(np.uint8)
region = np.zeros_like(skin)
region[236:566, 236:W] = 1
cand = cv2.morphologyEx((skin * region).astype(np.uint8), cv2.MORPH_CLOSE,
                        np.ones((5, 5), np.uint8))
_, lab = cv2.connectedComponents(cand)
arm_core = (lab == lab[292, 392]).astype(np.float32)
arm_core = cv2.morphologyEx(arm_core, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
arm_core *= (1 - band_below([(0, 508), (236, 508), (300, 496), (W - 1, 488)], 1.0))
arm_m = np.clip(cv2.GaussianBlur(cv2.dilate(arm_core, np.ones((5, 5), np.uint8)),
                                 (0, 0), 1.4), 0, 1)
arm_clear = np.clip(cv2.GaussianBlur(cv2.dilate(arm_core, np.ones((15, 15), np.uint8)),
                                     (0, 0), 2.0), 0, 1)
notch = poly_mask([(222, 404), (340, 404), (340, H), (222, H)], 1.0)

# --------------------------------------------------------------------- Torso
reco = (((above > 0.03) & (alpha > 0.35) &
         (band_below([(x, y - 34) for x, y in HEAD_CUT], 1.0) > 0.5)) |
        ((arm_core > 0.5) & (alpha > 0.35) & (below > 0.5))).astype(np.float32)
torso_rgb = inpaint(np.clip(RGB, 0, 255).astype(np.uint8), reco, 8)
torso_rgb = np.where((reco > 0.5)[..., None], cv2.GaussianBlur(torso_rgb, (0, 0), 1.3),
                     RGB)
torso_a = np.clip(np.maximum(alpha * below * (1 - arm_m), reco * alpha), 0, 1)
# Blaue Shirtflächen bleiben erhalten; nur Haut-/Halo-Reste des Arms fallen weg.
shirt_blue = ((alpha > 0.5) & (below > 0.5) & (RGB[..., 2] > RGB[..., 0] + 35) &
              (RGB[..., 2] > 80))
shirt_blue = cv2.erode(shirt_blue.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
torso_a[(arm_clear > 0.02) & (notch < 0.5) & (~shirt_blue)] = 0.0
emit('torso', np.dstack([torso_rgb, torso_a * 255]))

# ------------------------------------------------------- Unterarm + Hand
ax, ay = WRIST[0] - ELBOW[0], WRIST[1] - ELBOW[1]
n = (ax ** 2 + ay ** 2) ** 0.5
ax, ay = ax / n, ay / n
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
d = (xx - WRIST[0]) * ax + (yy - WRIST[1]) * ay          # >0 Richtung Finger
hand_side = np.clip((d - 0.0) / 2.0 + 0.5, 0, 1)
fore_side = np.clip((13.0 - d) / 2.0 + 0.5, 0, 1)
emit('forearm', np.dstack([RGB, alpha * arm_m * fore_side * 255]))
emit('hand', np.dstack([RGB, alpha * arm_m * hand_side * 255]))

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
for side, key in (('l', 'eyeL'), ('r', 'eyeR')):
    spec = FACE[key]
    raw = component(darker > 34, spec['browSeed'], spec['browBox'])
    raw = cv2.morphologyEx(raw.astype(np.uint8), cv2.MORPH_CLOSE,
                           np.ones((5, 5), np.uint8)) > 0
    brow_sel[side] = soften(raw.astype(np.float32), grow=1, sigma=0.9)
    FACE[key]['browBounds'] = [int(v) for v in
                               (np.nonzero(raw.any(0))[0].min(), np.nonzero(raw.any(0))[0].max(),
                                np.nonzero(raw.any(1))[0].min(), np.nonzero(raw.any(1))[0].max())]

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
m_mouth = soften(mouth_raw.astype(np.float32), grow=2, sigma=1.2)

# ------------------------------------------------- Kopfbasis rekonstruieren
# Nur Brauen, Iris und Mund werden ersetzt – alles andere bleibt im Original.
skin_valid = ((alpha > 0.5) & (above > 0.5) &
              (RGB[..., 0] > 185) & (RGB[..., 0] > RGB[..., 1] + 20) &
              (RGB[..., 1] > RGB[..., 2]) & (RGB[..., 0] - RGB[..., 2] > 30) &
              (brow_sel['l'] < 0.05) & (brow_sel['r'] < 0.05) & (m_mouth < 0.05))
base_rgb = diffuse(skin_valid,
                   np.clip(brow_sel['l'] + brow_sel['r'] + m_mouth, 0, 1))

# Augenweiß getrennt rekonstruieren (sonst zieht Hautton in die Lidspalte)
for side in ('l', 'r'):
    tmp = diffuse(sclera_src[side], iris_sel[side])
    base_rgb = np.where((iris_sel[side] > 0.02)[..., None], tmp, base_rgb)

emit('head_base', np.dstack([base_rgb, head_alpha * 255]))

# ------------------------------------------------------------- Einzelteile
for side in ('l', 'r'):
    emit('brow_' + side, np.dstack([RGB, head_alpha * brow_sel[side] * 255]))
    emit('iris_' + side, np.dstack([RGB, head_alpha * iris_sel[side] * 255]))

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

    # weiche Maske der Lidspalte für das gezeichnete geschlossene Lid
    cxm = sum(q[0] for q in pts) / len(pts)
    cym = sum(q[1] for q in pts) / len(pts)
    grown_pts = [(cxm + (q[0] - cxm) * 1.20, cym + (q[1] - cym) * 1.20) for q in pts]
    apsoft = poly_mask(grown_pts, 2.2)
    emit('apmask_' + side, np.dstack([np.full((H, W, 3), 255.0), apsoft * 255]))

    corner_l = min(pts, key=lambda q: q[0])
    corner_r = max(pts, key=lambda q: q[0])
    FACE[key].update({
        'apTop': int(apy0), 'apBottom': int(apy1),
        'apLeft': [int(corner_l[0]), int(corner_l[1])],
        'apRight': [int(corner_r[0]), int(corner_r[1])],
        'lidColTop': mean_rgb(topband & skin_near),
        'lidColBot': mean_rgb(botband & skin_near),
        'lashCol': mean_rgb(lashpix) if lashpix.sum() > 8 else [58, 36, 28],
    })

emit('mouth_joy', np.dstack([RGB, head_alpha * m_mouth * 255]))

# ----------------------------------------------------------------- schreiben
js = ('/* Automatisch erzeugt von tools/avatar-build/build_rig.py – nicht von Hand '
      'ändern. */\nwindow.HETEC_AVATAR_RIG = ' + json.dumps(meta, indent=1) + ';\n')
open(os.path.join(OUT, 'rig.js'), 'w', encoding='utf-8').write(js)
print('Ebenen geschrieben nach', OUT)
for k, v in meta['layers'].items():
    print('  %-10s %4dx%-4d @ %3d,%-3d' % (k, v['w'], v['h'], v['x'], v['y']))
