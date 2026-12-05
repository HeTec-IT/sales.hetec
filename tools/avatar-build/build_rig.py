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
    'eyeL': {'c': [128.5, 137.0], 'r': [22.0, 15.0], 'rot': 8.0,
             'iris': [127.5, 137.0, 11.5], 'lidTop': 124.0, 'lidBottom': 151.0},
    'eyeR': {'c': [188.0, 120.0], 'r': [17.5, 16.0], 'rot': 14.0,
             'iris': [187.5, 120.5, 11.0], 'lidTop': 104.0, 'lidBottom': 135.0},
    'browL': {'poly': [(100, 122), (110, 110), (124, 101), (140, 96), (150, 98),
                       (151, 106), (134, 107), (117, 117), (105, 127)]},
    'browR': {'poly': [(162, 107), (171, 96), (182, 88), (193, 82), (200, 85),
                       (197, 92), (184, 95), (172, 102), (166, 111)]},
    'mouth': {'c': [169.0, 181.0], 'rot': -11.5, 'w': 58.0,
              'poly': [(134, 181), (139, 172), (149, 166), (163, 163), (178, 161),
                       (191, 165), (200, 170), (203, 178), (197, 189), (186, 198),
                       (171, 202), (156, 200), (143, 192)]},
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


def rot_ellipse(spec, feather):
    c, rr = spec['c'], spec['r']
    return ellipse_mask((c[0] - rr[0], c[1] - rr[1], c[0] + rr[0], c[1] + rr[1]),
                        feather, spec['rot'])


m_eyeL = rot_ellipse(FACE['eyeL'], 1.1)
m_eyeR = rot_ellipse(FACE['eyeR'], 1.1)
m_mouth = poly_mask(FACE['mouth']['poly'], 1.5)
m_browL = poly_mask(FACE['browL']['poly'], 1.3)
m_browR = poly_mask(FACE['browR']['poly'], 1.3)


def iris_mask(spec):
    cx, cy, rad = spec['iris']
    return ellipse_mask((cx - rad, cy - rad, cx + rad, cy + rad), 0.7)


m_irisL, m_irisR = iris_mask(FACE['eyeL']), iris_mask(FACE['eyeR'])

for nm, em, im_ in (('l', m_eyeL, m_irisL), ('r', m_eyeR, m_irisR)):
    emit('iris_' + nm, np.dstack([RGB, head_alpha * im_ * em * 255]))
    fill = ((im_ > 0.2) & (em > 0.2)).astype(np.float32)
    rep = inpaint(np.clip(RGB, 0, 255).astype(np.uint8), fill, 5)
    out = np.where((fill > 0.5)[..., None], rep, RGB)
    emit('sclera_' + nm, np.dstack([out, head_alpha * em * 255]))

# Brauen nur über ihre Dunkelheit freistellen, damit keine Haut-/Haarränder
# mitwandern, wenn die Braue sich bewegt.
luma = RGB[..., 0] * 0.3 + RGB[..., 1] * 0.59 + RGB[..., 2] * 0.11
dark = np.clip((205.0 - luma) / 55.0, 0, 1)
dark = cv2.GaussianBlur(dark, (0, 0), 0.7)
emit('brow_l', np.dstack([RGB, head_alpha * m_browL * dark * 255]))
emit('brow_r', np.dstack([RGB, head_alpha * m_browR * dark * 255]))
emit('mouth_joy', np.dstack([RGB, head_alpha * m_mouth * 255]))

def grown(spec, f):
    c, rr = spec['c'], spec['r']
    return ellipse_mask((c[0] - rr[0] * f, c[1] - rr[1] * f,
                         c[0] + rr[0] * f, c[1] + rr[1] * f), 1.4, spec['rot'])


remove = np.clip(grown(FACE['eyeL'], 1.34) + grown(FACE['eyeR'], 1.34) +
                 m_mouth + m_browL + m_browR, 0, 1)
remove = cv2.GaussianBlur(cv2.dilate((remove > 0.1).astype(np.float32),
                                     np.ones((5, 5), np.uint8)), (0, 0), 1.2)

# Hautfeld rekonstruieren: nur echte Hautpixel dürfen in die Lücke diffundieren,
# sonst zieht cv2.inpaint Haar- und Wimperntöne ins Gesicht.
face_skin = ((alpha > 0.5) & (above > 0.5) & (remove < 0.15) &
             (RGB[..., 0] > 185) & (RGB[..., 0] > RGB[..., 1] + 20) &
             (RGB[..., 1] > RGB[..., 2]) & (RGB[..., 0] - RGB[..., 2] > 30)
             ).astype(np.float32)
fill = RGB * face_skin[..., None]
wgt = face_skin.copy()
for sigma in (2, 4, 8, 16, 32, 64):
    bf = cv2.GaussianBlur(fill, (0, 0), sigma)
    bw = cv2.GaussianBlur(wgt, (0, 0), sigma)
    todo = (wgt < 0.5) & (bw > 2e-4)
    if not todo.any():
        continue
    fill[todo] = (bf / np.maximum(bw, 1e-6)[..., None])[todo]
    wgt[todo] = 1.0
skin_plate = cv2.GaussianBlur(fill, (0, 0), 2.2)
base_rgb = RGB * (1 - remove)[..., None] + skin_plate * remove[..., None]
emit('head_base', np.dstack([base_rgb, head_alpha * 255]))

# ----------------------------------------------------------------- schreiben
js = ('/* Automatisch erzeugt von tools/avatar-build/build_rig.py – nicht von Hand '
      'ändern. */\nwindow.HETEC_AVATAR_RIG = ' + json.dumps(meta, indent=1) + ';\n')
open(os.path.join(OUT, 'rig.js'), 'w', encoding='utf-8').write(js)
print('Ebenen geschrieben nach', OUT)
for k, v in meta['layers'].items():
    print('  %-10s %4dx%-4d @ %3d,%-3d' % (k, v['w'], v['h'], v['x'], v['y']))
