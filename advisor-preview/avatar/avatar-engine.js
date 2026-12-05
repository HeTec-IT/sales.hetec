/*!
 * HeTec Smart Advisor – Avatar-Engine
 * -----------------------------------
 * 2D-Skelett- und Ebenenanimation (Live2D-Prinzip) für die bestehende
 * Beraterinnen-Illustration. Läuft vollständig lokal, ohne Bibliothek,
 * ohne externen Dienst und ohne Lizenzkosten.
 *
 * Aufbau
 *   - rig.js liefert Ebenen, Pivots und vermessene Gesichtsgeometrie.
 *   - Jede Ebene ist ein eigenes Bild mit Quell-Offset.
 *   - Die Bewegung entsteht aus Parametern (Kopfdrehung, Lidschluss,
 *     Brauen, Mundform, Armwinkel ...), die weich auf Zielwerte federn.
 *   - Der Mund wird pro Bild als Vektorform im Stil der Illustration
 *     gezeichnet; dadurch sind weiche Übergänge zwischen Visemen möglich.
 *
 * Öffentliche API: siehe HeTecAvatar.create() am Dateiende.
 */
(function (global) {
  'use strict';

  var RIG = global.HETEC_AVATAR_RIG;
  if (!RIG) { console.warn('[avatar] rig.js fehlt'); return; }

  /* ----------------------------------------------------------- Werkzeuge */
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  var rnd = function (a, b) { return a + Math.random() * (b - a); };
  var ease = function (t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; };

  /* Reproduzierbares, weiches Rauschen für unregelmäßige Eigenbewegung. */
  function Noise(seed) {
    var s = seed || 1, p = [];
    for (var i = 0; i < 256; i++) { s = (s * 1103515245 + 12345) & 0x7fffffff; p.push(s / 0x7fffffff); }
    this.at = function (t) {
      var i0 = Math.floor(t), f = t - i0;
      var a = p[(i0) & 255], b = p[(i0 + 1) & 255];
      var u = f * f * (3 - 2 * f);
      return (a + (b - a) * u) * 2 - 1;
    };
  }

  /* Gefederter Parameter: folgt dem Ziel mit Eigenfrequenz w und Dämpfung z.
   * Semi-implizite Integration mit Teilschritten – auch bei Bildaussetzern stabil. */
  function Spring(value, omega, zeta) {
    this.v = value; this.target = value; this.vel = 0;
    this.w = omega === undefined ? 8 : omega;
    this.z = zeta === undefined ? 1 : zeta;
  }
  Spring.prototype.step = function (dt) {
    var n = Math.min(8, Math.max(1, Math.ceil(dt / 0.008))), h = dt / n, i;
    for (i = 0; i < n; i++) {
      var a = this.w * this.w * (this.target - this.v) - 2 * this.z * this.w * this.vel;
      this.vel += a * h;
      this.v += this.vel * h;
    }
    return this.v;
  };
  Spring.prototype.set = function (v) { this.v = this.target = v; this.vel = 0; };

  /* --------------------------------------------------------- Viseme-Tabelle
   * open   0..1  Kieferöffnung
   * wide  -1..1  Mundbreite (1 = breit, -1 = gespitzt)
   * round  0..1  Lippenrundung
   * press  0..1  Lippen aufeinandergepresst (m, b, p)
   * bite   0..1  Oberzähne auf Unterlippe (f, w)
   */
  var VIS = {
    rest: { open: 0.00, wide: 0.12, round: 0.06, press: 0.00, bite: 0 },
    M: { open: 0.00, wide: 0.04, round: 0.12, press: 1.00, bite: 0 },
    F: { open: 0.12, wide: 0.28, round: 0.04, press: 0.25, bite: 1 },
    A: { open: 0.72, wide: 0.20, round: 0.08, press: 0, bite: 0 },
    E: { open: 0.40, wide: 0.80, round: 0.00, press: 0, bite: 0 },
    I: { open: 0.24, wide: 0.96, round: 0.00, press: 0, bite: 0 },
    O: { open: 0.52, wide: -0.42, round: 0.78, press: 0, bite: 0 },
    U: { open: 0.26, wide: -0.78, round: 1.00, press: 0, bite: 0 },
    C: { open: 0.28, wide: 0.48, round: 0.06, press: 0, bite: 0 },
    S: { open: 0.14, wide: 0.70, round: 0.00, press: 0, bite: 0 },
    L: { open: 0.36, wide: 0.44, round: 0.05, press: 0, bite: 0 }
  };

  var LATIN = {
    a: 'A', á: 'A', à: 'A', â: 'A', ä: 'A', ã: 'A', å: 'A', ą: 'A',
    e: 'E', é: 'E', è: 'E', ê: 'E', ë: 'E', ę: 'E',
    i: 'I', í: 'I', ì: 'I', î: 'I', ï: 'I', y: 'I', ı: 'I',
    o: 'O', ó: 'O', ò: 'O', ô: 'O', õ: 'O', ö: 'O',
    u: 'U', ú: 'U', ù: 'U', û: 'U', ü: 'U', ů: 'U',
    m: 'M', b: 'M', p: 'M',
    f: 'F', v: 'F', w: 'F',
    s: 'S', z: 'S', ş: 'S', ś: 'S', ž: 'S', ș: 'S', c: 'S', ç: 'S', ć: 'S',
    l: 'L', n: 'L', t: 'L', d: 'L', ł: 'L', ń: 'L', ț: 'L',
    r: 'C', g: 'C', ğ: 'C', h: 'C', j: 'C', k: 'C', q: 'C', x: 'C'
  };
  var CYR = {
    а: 'A', я: 'A', э: 'E', е: 'E', є: 'E', и: 'I', і: 'I', ы: 'I', й: 'I',
    о: 'O', ё: 'O', у: 'U', ю: 'U', ў: 'U',
    м: 'M', б: 'M', п: 'M', в: 'F', ф: 'F',
    с: 'S', з: 'S', ц: 'S', ш: 'S', щ: 'S', ч: 'S', ж: 'S',
    л: 'L', н: 'L', т: 'L', д: 'L', р: 'C', г: 'C', ґ: 'C', к: 'C', х: 'C'
  };
  var ARAB = {
    'ا': 'A', 'أ': 'A', 'آ': 'A', 'ى': 'A', 'ة': 'A', 'و': 'U', 'ؤ': 'U',
    'ي': 'I', 'ئ': 'I', 'م': 'M', 'ب': 'M', 'پ': 'M', 'ف': 'F', 'ڤ': 'F',
    'س': 'S', 'ش': 'S', 'ص': 'S', 'ز': 'S', 'ث': 'S', 'ذ': 'S', 'ظ': 'S',
    'ل': 'L', 'ن': 'L', 'ت': 'L', 'د': 'L', 'ط': 'L', 'ض': 'L',
    'ر': 'C', 'ك': 'C', 'ق': 'C', 'غ': 'C', 'خ': 'C', 'ح': 'C', 'ه': 'C',
    'ع': 'A', 'ج': 'C'
  };

  function visemeFor(ch) {
    if (!ch) return null;
    var c = ch.toLowerCase();
    if (/[\s]/.test(c)) return 'rest';
    if (/[.!?;:,،؛؟…]/.test(c)) return 'rest';
    if (LATIN[c]) return LATIN[c];
    if (CYR[c]) return CYR[c];
    if (ARAB[ch]) return ARAB[ch];
    if (/[؀-ۿ]/.test(ch)) return 'C';
    if (/[a-zà-ž]/.test(c)) return 'C';
    return null;
  }

  /* --------------------------------------------------------- Ausdruckssätze */
  var EXPR = {
    neutral: { smile: 0.42, browRaise: 0.05, browTilt: 0, eyeOpen: 1.00, squint: 0.00, headPitch: 0.00 },
    warm: { smile: 0.72, browRaise: 0.14, browTilt: 0, eyeOpen: 0.98, squint: 0.08, headPitch: 0.02 },
    listening: { smile: 0.55, browRaise: 0.30, browTilt: 0.15, eyeOpen: 1.00, squint: 0.00, headPitch: -0.06 },
    thinking: { smile: 0.14, browRaise: -0.28, browTilt: -0.35, eyeOpen: 0.86, squint: 0.22, headPitch: 0.10 },
    delighted: { smile: 1.00, browRaise: 0.52, browTilt: 0.10, eyeOpen: 0.84, squint: 0.42, headPitch: -0.04 },
    goodbye: { smile: 0.88, browRaise: 0.34, browTilt: 0.05, eyeOpen: 0.95, squint: 0.16, headPitch: -0.02 }
  };

  /* ---------------------------------------------------------------- Engine */
  function Avatar(canvas, opts) {
    opts = opts || {};
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d', { alpha: true });
    this.base = opts.basePath || 'avatar/';
    this.images = {};
    this.loaded = false;
    this.running = false;
    this.motion = opts.motion !== false;
    this.reduced = false;
    this.dpr = 1;
    this.maxDpr = opts.maxDpr || 1.75;
    this.cache = null; this.cacheScale = 0; this.lidBuf = {};
    this.renderMs = 8; this.minFrame = 0; this.acc = 0;
    this.t = 0;
    this.noise = new Noise(7);

    var S = RIG.source;
    this.margin = { l: 16, t: 32, r: 48, b: 4 };
    this.stage = { w: S.w + this.margin.l + this.margin.r,
                   h: S.h + this.margin.t + this.margin.b };

    /* Modellparameter */
    this.p = {
      headYaw: new Spring(0, 7.0, 0.90), headPitch: new Spring(0, 7.0, 0.90),
      headRoll: new Spring(0, 6.0, 0.95), headY: new Spring(0, 7.5, 0.90),
      bodyLean: new Spring(0, 4.0, 1.00),
      eyeOpenL: new Spring(1, 26, 1.00), eyeOpenR: new Spring(1, 26, 1.00),
      gazeX: new Spring(0.18, 22, 0.85), gazeY: new Spring(0.02, 22, 0.85),
      browRaise: new Spring(0.14, 12, 0.95), browTilt: new Spring(0, 12, 0.95),
      smile: new Spring(0.72, 11, 0.95), squint: new Spring(0.08, 12, 0.95),
      mOpen: new Spring(0, 25, 0.95), mWide: new Spring(0.12, 20, 1.00),
      mRound: new Spring(0.06, 19, 1.00), mPress: new Spring(0, 22, 1.00),
      mBite: new Spring(0, 22, 1.00),
      armAngle: new Spring(0, 26, 0.75), handAngle: new Spring(0, 30, 0.70),
      armLift: new Spring(0, 9, 0.90)
    };

    this.breath = 0;
    this.expr = 'warm';
    this.speaking = false;
    this.blink = { next: rnd(1.2, 3.0), phase: -1, dur: 0.17, pair: false };
    this.sacc = { next: rnd(0.8, 2.0) };
    this.gaze = { x: 0.18, y: 0.02 };
    this.gesture = null;
    this.visemeHold = 0;
    this.visemeCool = 0;
    this.jaw = 0;

    this.ready = this._load();
    this._bind();
  }

  Avatar.prototype._load = function () {
    var self = this, names = Object.keys(RIG.layers);
    return Promise.all(names.map(function (n) {
      return new Promise(function (res) {
        var im = new Image();
        im.decoding = 'async';
        im.onload = function () { self.images[n] = im; res(); };
        im.onerror = function () { res(); };
        im.src = self.base + RIG.layers[n].file;
      });
    })).then(function () {
      self.loaded = true;
      self.cacheScale = 0;
      self._resize();
      self.render(0);
      return self;
    });
  };

  Avatar.prototype._bind = function () {
    var self = this;
    this._mq = global.matchMedia ? global.matchMedia('(prefers-reduced-motion: reduce)') : null;
    var apply = function () { self.reduced = !!(self._mq && self._mq.matches); };
    apply();
    if (this._mq && this._mq.addEventListener) this._mq.addEventListener('change', function () { apply(); self.render(0); });

    if (global.ResizeObserver) {
      this._ro = new ResizeObserver(function () { self._resize(); self.render(0); });
      this._ro.observe(this.canvas);
    } else {
      global.addEventListener('resize', function () { self._resize(); self.render(0); });
    }
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) self.stop(); else self.start();
    });
  };

  Avatar.prototype._resize = function () {
    var r = this.canvas.getBoundingClientRect();
    var w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
    var dpr = Math.min(global.devicePixelRatio || 1, this.maxDpr);
    if (this.canvas.width !== Math.round(w * dpr) || this.canvas.height !== Math.round(h * dpr)) {
      this.canvas.width = Math.round(w * dpr);
      this.canvas.height = Math.round(h * dpr);
    }
    this.dpr = dpr; this.cssW = w; this.cssH = h;
    this._rescale();
  };

  /* Ebenen einmalig in Zielauflösung vorskalieren. Danach zeichnet jedes Bild
   * 1:1 – das spart auf Tablets den teuren Hochskalier-Schritt pro Frame. */
  Avatar.prototype._rescale = function () {
    if (!this.loaded || !this.cssW) return;
    var sc = Math.min(this.cssW / this.stage.w, this.cssH / this.stage.h) * this.dpr;
    if (!(sc > 0)) return;
    if (this.cacheScale && Math.abs(sc - this.cacheScale) / this.cacheScale < 0.04) return;
    this.cacheScale = sc;
    this.cache = {};
    this.lidBuf = {};
    for (var n in RIG.layers) {
      var L = RIG.layers[n], im = this.images[n];
      if (!im) continue;
      var cw = Math.max(1, Math.round(L.w * sc)), ch = Math.max(1, Math.round(L.h * sc));
      var cv = document.createElement('canvas');
      cv.width = cw; cv.height = ch;
      var g = cv.getContext('2d');
      g.imageSmoothingEnabled = true;
      g.imageSmoothingQuality = 'high';
      g.drawImage(im, 0, 0, cw, ch);
      this.cache[n] = cv;
    }
  };

  /* --------------------------------------------------------- Steuerbefehle */
  Avatar.prototype.setMotion = function (on) {
    this.motion = !!on;
    if (!this.motion) { this.restPose(); this.render(0); this.stop(); }
    else this.start();
  };

  Avatar.prototype.restPose = function () {
    var e = EXPR[this.expr] || EXPR.warm, p = this.p;
    p.headYaw.set(0); p.headPitch.set(0); p.headRoll.set(0); p.headY.set(0);
    p.bodyLean.set(0); p.eyeOpenL.set(1); p.eyeOpenR.set(1);
    p.gazeX.set(0.18); p.gazeY.set(0.02);
    p.browRaise.set(e.browRaise); p.browTilt.set(e.browTilt);
    p.smile.set(e.smile); p.squint.set(e.squint);
    p.mOpen.set(0); p.mWide.set(0.3); p.mRound.set(0.05); p.mPress.set(0); p.mBite.set(0);
    p.armAngle.set(0); p.handAngle.set(0); p.armLift.set(0);
    this.breath = 0; this.gesture = null;
  };

  Avatar.prototype.setExpression = function (name) {
    if (!EXPR[name]) return;
    this.expr = name;
    var e = EXPR[name], p = this.p;
    p.browRaise.target = e.browRaise; p.browTilt.target = e.browTilt;
    p.smile.target = e.smile; p.squint.target = e.squint;
    p.headPitch.target = e.headPitch;
  };

  Avatar.prototype.lookAt = function (where) {
    if (where === 'user') { this.gaze = { x: 0.05, y: 0.00 }; }
    else if (where === 'panel') { this.gaze = { x: 0.78, y: 0.10 }; }
    else if (where === 'up') { this.gaze = { x: -0.35, y: -0.70 }; }
    else if (where === 'hand') { this.gaze = { x: 0.95, y: -0.25 }; }
    else { this.gaze = { x: 0.18, y: 0.02 }; }
    this.sacc.next = 0.05;
  };

  Avatar.prototype.playGesture = function (name) {
    if (!this.motion || this.reduced) return;
    var dur = { wave: 2.1, present: 1.5, point: 1.6, think: 1.8, cheer: 1.4, bye: 2.3 }[name];
    if (!dur) return;
    this.gesture = { name: name, t: 0, dur: dur };
    this.start();
  };

  /* Szene = kombinierter Zustand aus Ausdruck, Blick und Geste. */
  Avatar.prototype.setScene = function (scene) {
    switch (scene) {
      case 'welcome':
        this.setExpression('warm'); this.lookAt('user'); this.playGesture('wave'); break;
      case 'question':
        this.setExpression('listening'); this.lookAt('panel'); this.playGesture('present'); break;
      case 'answered':
        this.setExpression('delighted'); this.lookAt('user'); break;
      case 'thinking':
        this.setExpression('thinking'); this.lookAt('up'); this.playGesture('think'); break;
      case 'result':
        this.setExpression('delighted'); this.lookAt('panel'); this.playGesture('cheer'); break;
      case 'options':
        this.setExpression('warm'); this.lookAt('panel'); this.playGesture('point'); break;
      case 'summary':
        this.setExpression('warm'); this.lookAt('panel'); break;
      case 'goodbye':
        this.setExpression('goodbye'); this.lookAt('user'); this.playGesture('bye'); break;
      default:
        this.setExpression('warm'); this.lookAt('default');
    }
  };

  Avatar.prototype.setSpeaking = function (on) {
    this.speaking = !!on;
    if (!on) { this.applyViseme('rest', 0.5); }
    else this.start();
  };

  Avatar.prototype.applyViseme = function (key, strength) {
    var v = VIS[key] || VIS.rest, s = strength === undefined ? 1 : strength, p = this.p;
    p.mOpen.target = v.open * s;
    p.mWide.target = v.wide * s + 0.15 * (1 - s);
    p.mRound.target = v.round * s;
    p.mPress.target = v.press * s;
    p.mBite.target = v.bite * s;
  };

  /* Ein getipptes Zeichen -> Mundform. Wird vom Sprechtext aufgerufen. */
  Avatar.prototype.speakGlyph = function (ch) {
    if (!this.motion || this.reduced) return;
    var key = visemeFor(ch);
    if (!key) return;
    /* Silbentempo: Vokale und Pausen immer, Konsonanten nur außerhalb der Sperre */
    var vowel = 'AEIOU'.indexOf(key) >= 0 || key === 'rest';
    if (!vowel && this.visemeCool > 0) return;
    this.visemeCool = vowel ? 0.055 : 0.075;
    /* leichte Variation, damit nicht jede Silbe identisch aussieht */
    var s = key === 'rest' ? 1 : (vowel ? 0.88 : 0.70) + Math.random() * 0.16;
    this.applyViseme(key, s);
    this.visemeHold = key === 'rest' ? 0.16 : 0.1;
    if (key === 'rest') { this.p.headPitch.target = (EXPR[this.expr] || EXPR.warm).headPitch + 0.05; }
    this.start();
  };

  /* Kiefer aus Lautstärke/Takt, wenn kein Zeichenstrom vorliegt (Sprachausgabe). */
  Avatar.prototype.driveJaw = function (level) { this.jaw = clamp(level, 0, 1); };

  /* ------------------------------------------------------------- Lebenslauf */
  Avatar.prototype.start = function () {
    if (this.running || !this.motion || this.reduced) return;
    this.running = true;
    var self = this, last = performance.now();
    var loop = function (now) {
      if (!self.running) return;
      var dt = Math.min(0.05, (now - last) / 1000); last = now;
      self.t += dt;
      self.update(dt);
      self.acc += dt;
      if (self.acc >= self.minFrame) {
        self.acc = 0;
        var t0 = performance.now();
        self.render(dt);
        self.renderMs = self.renderMs * 0.9 + (performance.now() - t0) * 0.1;
        /* Zeichnet das Gerät langsam, auf 30 bzw. 20 Bilder/s zurückgehen. */
        self.minFrame = self.renderMs > 22 ? 0.049 : self.renderMs > 11 ? 0.032 : 0;
      }
      self._raf = requestAnimationFrame(loop);
    };
    this._raf = requestAnimationFrame(loop);
  };

  Avatar.prototype.stop = function () {
    this.running = false;
    if (this._raf) cancelAnimationFrame(this._raf);
  };

  Avatar.prototype.destroy = function () {
    this.stop();
    if (this._ro) this._ro.disconnect();
  };

  /* ---------------------------------------------------------------- Update */
  Avatar.prototype.update = function (dt) {
    var p = this.p, t = this.t;

    /* Atmung: langsame, ungleichmäßige Sinuswelle */
    this.breath = Math.sin(t * 1.08) * 0.5 + 0.5 + this.noise.at(t * 0.35) * 0.12;

    /* Eigenbewegung des Kopfes: zwei überlagerte Rauschkanäle */
    var amp = this.speaking ? 1.25 : 1.0;
    p.headYaw.target = this.noise.at(t * 0.21) * 0.34 * amp + this.noise.at(t * 0.7 + 40) * 0.08;
    p.headPitch.target = (EXPR[this.expr] || EXPR.warm).headPitch +
      this.noise.at(t * 0.17 + 11) * 0.22 * amp;
    p.headRoll.target = this.noise.at(t * 0.13 + 23) * 0.30;
    p.headY.target = this.noise.at(t * 0.24 + 61) * 0.5;
    p.bodyLean.target = this.noise.at(t * 0.07 + 90) * 0.5;

    /* Blinzeln */
    var bl = this.blink;
    bl.next -= dt;
    if (bl.phase < 0 && bl.next <= 0) {
      bl.phase = 0; bl.pair = Math.random() < 0.22;
      bl.next = rnd(2.4, 6.4) * (this.speaking ? 0.8 : 1);
    }
    if (bl.phase >= 0) {
      bl.phase += dt;
      var d = bl.dur, v;
      if (bl.phase < d * 0.42) v = 1 - bl.phase / (d * 0.42);
      else if (bl.phase < d * 0.58) v = 0;
      else if (bl.phase < d) v = (bl.phase - d * 0.58) / (d * 0.42);
      else { v = 1; bl.phase = bl.pair ? (bl.pair = false, 0) : -1; }
      p.eyeOpenL.set(clamp(v, 0, 1));
      p.eyeOpenR.set(clamp(v, 0, 1));
    } else {
      var open = 1 - p.squint.v * 0.30;
      p.eyeOpenL.target = open; p.eyeOpenR.target = open;
    }

    /* Sakkaden: kleine, schnelle Blicksprünge um das Blickziel herum */
    this.sacc.next -= dt;
    if (this.sacc.next <= 0) {
      this.sacc.next = rnd(0.9, 3.2);
      p.gazeX.target = clamp(this.gaze.x + rnd(-0.22, 0.22), -1, 1);
      p.gazeY.target = clamp(this.gaze.y + rnd(-0.18, 0.18), -1, 1);
    }

    /* Gesten */
    if (this.gesture) {
      var G = this.gesture; G.t += dt;
      var u = clamp(G.t / G.dur, 0, 1), w = Math.sin(Math.PI * u); /* Ein-/Ausblendung */
      if (G.name === 'wave') {
        p.armLift.target = w * 1.0;
        p.armAngle.target = -10 * w + Math.sin(G.t * 15.5) * 9 * w;
        p.handAngle.target = Math.sin(G.t * 15.5 + 0.7) * 15 * w;
      } else if (G.name === 'present') {
        p.armLift.target = w * 0.35;
        p.armAngle.target = -5 * w; p.handAngle.target = 7 * w;
      } else if (G.name === 'point') {
        p.armLift.target = w * 0.5;
        p.armAngle.target = -9 * w; p.handAngle.target = -6 * w;
      } else if (G.name === 'think') {
        p.armLift.target = -w * 0.55;
        p.armAngle.target = 9 * w; p.handAngle.target = 5 * w;
      } else if (G.name === 'cheer') {
        p.armLift.target = w * 0.9;
        p.armAngle.target = -13 * w + Math.sin(G.t * 9) * 4 * w;
        p.handAngle.target = -8 * w;
      } else if (G.name === 'bye') {
        p.armLift.target = w * 0.95;
        p.armAngle.target = -12 * w + Math.sin(G.t * 11.5) * 11 * w;
        p.handAngle.target = Math.sin(G.t * 11.5 + 0.6) * 13 * w;
      }
      if (u >= 1) { this.gesture = null; p.armAngle.target = 0; p.handAngle.target = 0; p.armLift.target = 0; }
    } else {
      /* ruhige Hand: minimale Eigenbewegung, kein Dauerwackeln */
      p.armAngle.target = this.noise.at(t * 0.11 + 5) * 1.5;
      p.handAngle.target = this.noise.at(t * 0.15 + 70) * 2.2;
      p.armLift.target = this.noise.at(t * 0.09 + 31) * 0.12;
    }

    /* Mund: nach jedem Viseme kurz halten, danach entspannen */
    if (this.visemeCool > 0) this.visemeCool -= dt;
    if (this.visemeHold > 0) {
      this.visemeHold -= dt;
      if (this.visemeHold <= 0 && !this.speaking) this.applyViseme('rest', 1);
    }
    if (this.jaw > 0) {
      p.mOpen.target = Math.max(p.mOpen.target, this.jaw * 0.7);
      this.jaw = Math.max(0, this.jaw - dt * 2.2);
    }
    if (!this.speaking && this.visemeHold <= 0) {
      /* geschlossenes, freundliches Lächeln im Ruhezustand */
      p.mOpen.target = 0.08 + this.p.smile.v * 0.55;
      p.mWide.target = 0.16 + this.p.smile.v * 0.50;
      p.mRound.target = 0.05; p.mPress.target = 0; p.mBite.target = 0;
    }

    for (var k in p) if (p[k] instanceof Spring) p[k].step(dt);
  };

  /* ---------------------------------------------------------------- Render */
  Avatar.prototype.render = function () {
    if (!this.loaded) return;
    var ctx = this.ctx, p = this.p, L = RIG.layers, PV = RIG.pivots;
    if (!this.cssW) this._resize();

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

    var sc = Math.min(this.cssW / this.stage.w, this.cssH / this.stage.h);
    var ox = (this.cssW - this.stage.w * sc) / 2;
    var oy = this.cssH - this.stage.h * sc;          /* unten ausgerichtet */
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.translate(ox, oy);
    ctx.scale(sc, sc);
    ctx.translate(this.margin.l, this.margin.t);
    ctx.imageSmoothingQuality = 'low';

    var moving = this.motion && !this.reduced;
    var breath = moving ? this.breath : 0;
    var lean = moving ? p.bodyLean.v : 0;

    /* --- Körper ------------------------------------------------------- */
    ctx.save();
    var bx = lean * 2.2, by = -breath * 1.6;
    ctx.translate(RIG.source.w / 2 + bx, RIG.source.h);
    ctx.rotate(lean * 0.0032);
    ctx.scale(1 + breath * 0.0022, 1 + breath * 0.0042);
    ctx.translate(-RIG.source.w / 2, -RIG.source.h + by * 0.4);

    this._img(ctx, 'torso');

    /* --- erhobener Arm ------------------------------------------------ */
    ctx.save();
    var lift = moving ? p.armLift.v : 0;
    ctx.translate(PV.elbow[0], PV.elbow[1] - lift * 4);
    ctx.rotate(((moving ? p.armAngle.v : 0)) * Math.PI / 180);
    ctx.translate(-PV.elbow[0], -PV.elbow[1]);
    this._img(ctx, 'forearm');
    ctx.save();
    ctx.translate(PV.wrist[0], PV.wrist[1]);
    ctx.rotate(((moving ? p.handAngle.v : 0)) * Math.PI / 180);
    ctx.translate(-PV.wrist[0], -PV.wrist[1]);
    this._img(ctx, 'hand');
    ctx.restore();
    ctx.restore();

    /* --- Kopf --------------------------------------------------------- */
    var yaw = moving ? p.headYaw.v : 0;
    var pitch = moving ? p.headPitch.v : 0;
    var roll = moving ? p.headRoll.v : 0;
    ctx.save();
    ctx.translate(PV.neck[0], PV.neck[1]);
    ctx.rotate(roll * 0.052);
    ctx.translate(yaw * 3.4, pitch * 3.0 + (moving ? p.headY.v : 0) - breath * 1.1);
    ctx.scale(1 - Math.abs(yaw) * 0.012, 1 - Math.abs(pitch) * 0.008);
    ctx.translate(-PV.neck[0], -PV.neck[1]);

    this._img(ctx, 'head_base');

    /* Gesichtsteile bewegen sich relativ zum Kopf (Parallaxe = 3D-Eindruck) */
    var fx = yaw * 3.1, fy = pitch * 2.4;
    this._eye(ctx, 'l', fx, fy);
    this._eye(ctx, 'r', fx, fy);
    this._brow(ctx, 'l', fx, fy);
    this._brow(ctx, 'r', fx, fy);
    this._mouthLayer(ctx, fx * 1.15, fy * 1.2);

    ctx.restore();
    ctx.restore();
  };

  Avatar.prototype._img = function (ctx, name, dx, dy) {
    var L = RIG.layers[name];
    var im = (this.cache && this.cache[name]) || this.images[name];
    if (!L || !im) return;
    ctx.drawImage(im, L.x + (dx || 0), L.y + (dy || 0), L.w, L.h);
  };

  /* Lidspalte als weiche geschlossene Kurve (Clip für Iris und Lid). */
  Avatar.prototype._aperture = function (ctx, F, grow) {
    var p = F.aperture, n = p.length, i, g = grow || 0;
    var cx = 0, cy = 0;
    for (i = 0; i < n; i++) { cx += p[i][0]; cy += p[i][1]; }
    cx /= n; cy /= n;
    var q = [];
    for (i = 0; i < n; i++) {
      q.push([cx + (p[i][0] - cx) * (1 + g), cy + (p[i][1] - cy) * (1 + g)]);
    }
    ctx.beginPath();
    ctx.moveTo((q[n - 1][0] + q[0][0]) / 2, (q[n - 1][1] + q[0][1]) / 2);
    for (i = 0; i < n; i++) {
      var a = q[i], b = q[(i + 1) % n];
      ctx.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
    }
    ctx.closePath();
  };

  Avatar.prototype._eye = function (ctx, side, fx, fy) {
    var F = RIG.face[side === 'l' ? 'eyeL' : 'eyeR'];
    var open = clamp((side === 'l' ? this.p.eyeOpenL.v : this.p.eyeOpenR.v), 0, 1);
    var gx = this.p.gazeX.v * 2.0, gy = this.p.gazeY.v * 1.4;

    ctx.save();
    ctx.translate(fx, fy);

    /* Iris folgt dem Blick, bleibt aber in der Lidspalte. */
    ctx.save();
    this._aperture(ctx, F, 0.04);
    ctx.clip();
    this._img(ctx, 'iris_' + side, gx, gy - (1 - open) * 1.8);
    ctx.restore();

    /* Geschlossenes Lid: vektoriell gezeichnet, über eine weiche Maske
     * der Lidspalte eingeblendet – dadurch kein sichtbarer Rand. */
    if (open < 0.985) this._lid(ctx, side, F, open);
    ctx.restore();
  };


  Avatar.prototype._lid = function (ctx, side, F, open) {
    var MK = RIG.layers['apmask_' + side], mimg = this.images['apmask_' + side];
    if (!MK || !mimg) return;
    var sc = this.cacheScale || 1;
    var key = side;
    var buf = this.lidBuf[key];
    var bw = Math.max(2, Math.ceil(MK.w * sc)), bh = Math.max(2, Math.ceil(MK.h * sc));
    if (!buf || buf.cv.width !== bw || buf.cv.height !== bh) {
      var cv = document.createElement('canvas');
      cv.width = bw; cv.height = bh;
      buf = this.lidBuf[key] = { cv: cv, g: cv.getContext('2d') };
    }
    var g = buf.g;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, bw, bh);
    g.setTransform(sc, 0, 0, sc, -MK.x * sc, -MK.y * sc);

    var L = F.apLeft, R = F.apRight;
    var cx = (L[0] + R[0]) / 2, hw = Math.max(4, (R[0] - L[0]) / 2);
    var tilt = (R[1] - L[1]) / (R[0] - L[0]);
    var t = 1 - open;
    var lidY = F.apTop - 1.5 + (F.apBottom - F.apTop + 3.5) * t;
    var edge = function (x) {
      var u = (x - cx) / hw;
      return lidY + tilt * (x - cx) + 1.7 * (1 - u * u);
    };

    g.beginPath();
    g.moveTo(MK.x - 2, MK.y - 2);
    g.lineTo(MK.x + MK.w + 2, MK.y - 2);
    g.lineTo(MK.x + MK.w + 2, edge(MK.x + MK.w + 2));
    g.quadraticCurveTo(cx, edge(cx) + 1.9, MK.x - 2, edge(MK.x - 2));
    g.closePath();
    var grad = g.createLinearGradient(0, F.apTop - 4, 0, F.apBottom + 4);
    grad.addColorStop(0, 'rgb(' + F.lidColTop.join(',') + ')');
    grad.addColorStop(1, 'rgb(' + F.lidColBot.join(',') + ')');
    g.fillStyle = grad;
    g.fill();

    /* Lidfalte */
    g.globalAlpha = 0.14 * Math.min(1, t * 2.2);
    g.strokeStyle = 'rgb(' + F.lashCol.join(',') + ')';
    g.lineWidth = 1.1;
    g.beginPath();
    g.moveTo(L[0] + 1, edge(L[0] + 1) - 3.6);
    g.quadraticCurveTo(cx, edge(cx) - 1.8, R[0] - 1, edge(R[0] - 1) - 3.6);
    g.stroke();

    /* Wimpernkante */
    g.globalAlpha = Math.min(1, t * 3.2);
    g.lineCap = 'round';
    g.lineWidth = 1.4 + 1.0 * t;
    g.beginPath();
    g.moveTo(L[0] - 0.5, edge(L[0] - 0.5));
    g.quadraticCurveTo(cx, edge(cx) + 2.2, R[0] + 0.5, edge(R[0] + 0.5));
    g.stroke();
    g.globalAlpha = 1;

    /* weiche Begrenzung auf die Lidspalte */
    g.globalCompositeOperation = 'destination-in';
    g.drawImage(mimg, MK.x, MK.y, MK.w, MK.h);
    g.globalCompositeOperation = 'source-over';

    ctx.drawImage(buf.cv, MK.x, MK.y, MK.w, MK.h);
  };

  Avatar.prototype._brow = function (ctx, side, fx, fy) {
    var raise = this.p.browRaise.v, tilt = this.p.browTilt.v * (side === 'l' ? 1 : -1);
    var L = RIG.layers['brow_' + side];
    if (!L) return;
    var px = L.x + L.w / 2, py = L.y + L.h * 0.62;
    ctx.save();
    ctx.translate(fx, fy - raise * 2.8);
    ctx.translate(px, py);
    ctx.rotate(tilt * 0.085);
    ctx.translate(-px, -py);
    this._img(ctx, 'brow_' + side);
    ctx.restore();
  };


  /* Mund in einen kleinen Puffer zeichnen, dort einmal leicht weichzeichnen
   * und als fertiges Bild einsetzen. Das kostet pro Bild nur eine kleine
   * Filteroperation und fügt den Mund in die gemalte Oberfläche ein. */
  Avatar.prototype._mouthLayer = function (ctx, fx, fy) {
    if (this.canBlur === undefined) {
      try {
        var probe = document.createElement('canvas').getContext('2d');
        probe.filter = 'blur(1px)';
        this.canBlur = (probe.filter === 'blur(1px)');
      } catch (e) { this.canBlur = false; }
    }
    if (!this.canBlur) { this._mouth(ctx, fx, fy); return; }
    var M = RIG.face.mouth, p = this.p;
    var R = { x: M.c[0] - 52, y: M.c[1] - 34, w: 104, h: 70 };
    var sc = this.cacheScale || 1;
    var bw = Math.max(4, Math.ceil(R.w * sc)), bh = Math.max(4, Math.ceil(R.h * sc));
    var buf = this.mouthBuf;
    if (!buf || buf.a.width !== bw || buf.a.height !== bh) {
      var a = document.createElement('canvas'), b = document.createElement('canvas');
      a.width = b.width = bw; a.height = b.height = bh;
      buf = this.mouthBuf = { a: a, b: b, ga: a.getContext('2d'), gb: b.getContext('2d'), sig: '' };
    }
    /* Nur neu zeichnen, wenn sich die Mundform merklich geändert hat. */
    var sig = [p.mOpen.v, p.mWide.v, p.mRound.v, p.mPress.v, p.mBite.v, p.smile.v]
      .map(function (v) { return Math.round(v * 60); }).join(',');
    if (sig !== buf.sig) {
      buf.sig = sig;
      var ga = buf.ga, gb = buf.gb;
      ga.setTransform(1, 0, 0, 1, 0, 0); ga.clearRect(0, 0, bw, bh);
      ga.setTransform(sc, 0, 0, sc, -R.x * sc, -R.y * sc);
      this._mouth(ga, 0, 0);
      gb.setTransform(1, 0, 0, 1, 0, 0); gb.clearRect(0, 0, bw, bh);
      gb.filter = 'blur(' + (0.34 * sc).toFixed(2) + 'px)';
      gb.drawImage(buf.a, 0, 0);
      gb.filter = 'none';
    }
    ctx.drawImage(buf.b, R.x + fx, R.y + fy, R.w, R.h);
  };

  /* ------------------------------------------------- prozeduraler Mund
   * Eine einzige geschlossene Lippensilhouette, darin nacheinander
   * Oberlippe, Mundhöhle, Zähne und Glanzlicht. Dadurch können sich
   * keine Formen überlagern, egal wie weit der Mund geöffnet ist.
   */
  Avatar.prototype._mouth = function (ctx, fx, fy) {
    var M = RIG.face.mouth, p = this.p;
    var open = clamp(p.mOpen.v, 0, 1);
    var wide = clamp(p.mWide.v, -1, 1);
    var round = clamp(p.mRound.v, 0, 1);
    var press = clamp(p.mPress.v, 0, 1);
    var bite = clamp(p.mBite.v, 0, 1);
    var smile = clamp(p.smile.v, -0.3, 1);

    ctx.save();
    ctx.translate(M.c[0] + fx, M.c[1] + fy);
    ctx.rotate(M.rot * Math.PI / 180);

    var hw = (M.w / 2) * (0.76 + 0.24 * (wide * 0.5 + 0.5)) *
             (1 - 0.28 * round) * (1 + 0.05 * smile);
    var gap = 18.0 * open * (1 - 0.85 * press);
    var iT = -gap * 0.40, iB = gap * 0.60;
    var cY = -4.2 * smile;
    var tU = 4.4 + 1.6 * round + 0.8 * press - 0.8 * open;
    var tL = 8.4 + 2.1 * round + 0.9 * press - 1.1 * open;
    var uO = iT - tU, lO = iB + tL;

    /* Dreiviertelansicht: die vom Betrachter abgewandte (linke) Mundhälfte
     * ist verkürzt und schlanker, die zugewandte (rechte) voller. Ohne diese
     * Asymmetrie wirkt der gedrehte Mund wie ein schräger Strich. */
    var ASYM_X = 0.16, ASYM_T = 0.22;
    var US = [-1, -0.9, -0.78, -0.62, -0.44, -0.24, 0, 0.24, 0.44, 0.62, 0.78, 0.9, 1];

    /* Mundwinkel: die Lippenkanten enden kurz davor und mit kleiner Resthöhe,
     * sonst laufen sie in einen spitzen Zipfel aus. */
    function px(u, inset) {
      var x = hw * (u + ASYM_X * (1 - u * u) * 0.5);
      if (inset) x -= (u > 0 ? 1 : u < 0 ? -1 : 0) * inset * Math.pow(u * u, 3);
      return x;
    }
    function py(u, yEnd, pw, bow, cv) {
      var k = Math.pow(Math.max(0, 1 - u * u), pw);
      var y = cY + (yEnd - cY) * k * (1 + ASYM_T * u);
      if (bow) y += bow * Math.exp(-(u / 0.26) * (u / 0.26));
      if (cv) y += cv * Math.pow(u * u, 2);
      return y;
    }
    /* weicher Streckenzug durch die Profilpunkte */
    function trace(yEnd, pw, bow, rev, cv, inset) {
      var pts = [], i, u;
      for (i = 0; i < US.length; i++) {
        u = rev ? US[US.length - 1 - i] : US[i];
        pts.push([px(u, inset), py(u, yEnd, pw, bow, cv)]);
      }
      for (i = 0; i < pts.length - 1; i++) {
        var a = pts[i], b = pts[i + 1];
        if (i === 0) { ctx.lineTo((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); continue; }
        ctx.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
      }
      ctx.lineTo(pts[pts.length - 1][0], pts[pts.length - 1][1]);
    }
    var CIN = 1.1, CVU = -0.55, CVL = 0.55, CVI = 0.18;
    function upperOuter() { trace(uO, 0.92, 1.4, false, CVU, CIN); }
    function lowerOuter() { trace(lO, 0.82, 0, true, CVL, CIN); }
    function innerTop(dir) {
      trace(Math.min(iT, cY - 0.3), 0.85, 0, dir < 0, -CVI, CIN * 0.5);
    }
    function innerBot(dir) {
      trace(Math.max(iB, cY + 0.3), 0.85, 0, dir < 0, CVI, CIN * 0.5);
    }
    var LX = px(-1, CIN), RX = px(1, CIN);
    var LXi = px(-1, CIN * 0.5), RXi = px(1, CIN * 0.5);

    /* 1 – weicher Schatten unter der Unterlippe (setzt den Mund ins Kinn) */
    ctx.save();
    ctx.globalAlpha = 0.07 + 0.03 * open;
    var sg = ctx.createLinearGradient(0, lO, 0, lO + 4.5);
    sg.addColorStop(0, '#95503a'); sg.addColorStop(1, 'rgba(149,80,58,0)');
    ctx.fillStyle = sg;
    ctx.beginPath();
    ctx.moveTo(LX * 0.88, cY + 1.2);
    ctx.bezierCurveTo(px(-0.45), lO + 4.6, px(0.45), lO + 4.6, RX * 0.88, cY + 1.2);
    ctx.bezierCurveTo(px(0.45), lO + 0.6, px(-0.45), lO + 0.6, LX * 0.88, cY + 1.2);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    /* 2 – Lippenkörper als eine Silhouette */
    ctx.beginPath();
    ctx.moveTo(LX, cY + CVU);
    upperOuter();
    lowerOuter();
    ctx.closePath();
    var body = ctx.createLinearGradient(0, iT - 0.5, 0, lO);
    body.addColorStop(0, '#c2694c');
    body.addColorStop(0.42, '#dd8463');
    body.addColorStop(0.84, '#cf7651');
    body.addColorStop(1, '#b45b3c');
    ctx.fillStyle = body;
    ctx.fill();

    /* 3 – Oberlippe dunkler absetzen */
    ctx.beginPath();
    ctx.moveTo(LX, cY + CVU);
    upperOuter();
    ctx.lineTo(RXi, cY - CVI);
    innerTop(-1);
    ctx.closePath();
    var ug = ctx.createLinearGradient(0, uO, 0, Math.min(iT, cY - 0.3));
    ug.addColorStop(0, '#b4704f');
    ug.addColorStop(0.5, '#9d5a42');
    ug.addColorStop(1, '#8c4d38');
    ctx.fillStyle = ug;
    ctx.fill();
    /* dunkle Lippenkante (Vermillionrand) */
    ctx.save();
    ctx.globalAlpha = 0.38;
    ctx.strokeStyle = '#7a3f2d';
    ctx.lineWidth = 1.0;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(LX, cY + CVU);
    upperOuter();
    ctx.stroke();
    ctx.restore();

    /* zarter Lichtsaum auf der Oberlippenkante */
    ctx.save();
    ctx.globalAlpha = 0.16;
    ctx.strokeStyle = '#f2c3a6';
    ctx.lineWidth = 0.7;
    ctx.beginPath();
    ctx.moveTo(LX * 0.9, cY - 0.2);
    ctx.bezierCurveTo(px(-0.4), uO + 0.6, px(0.4), uO + 0.2, RX * 0.9, cY - 0.2);
    ctx.stroke();
    ctx.restore();

    /* 4 – Mundhöhle mit Zähnen */
    if (gap > 0.8) {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(LXi, cY - CVI);
      innerTop(1);
      innerBot(-1);
      ctx.closePath();
      var cavA = clamp((gap - 0.8) / 3.0, 0, 1);
      ctx.fillStyle = 'rgba(58,21,17,' + (0.35 + 0.65 * cavA).toFixed(3) + ')';
      ctx.fill();
      ctx.clip();
      var th = Math.min(gap * 0.78, 7.2);
      var tvis = clamp((gap - 2.4) / 1.8, 0, 1) * (1 - 0.72 * round);
      if (th > 0.7 && tvis > 0.02) {
        ctx.globalAlpha = tvis;
        var tg = ctx.createLinearGradient(0, iT - 0.5, 0, iT + th + 1.2);
        tg.addColorStop(0, '#dccdc0');
        tg.addColorStop(0.30, '#fbf6f0');
        tg.addColorStop(1, '#eee2d7');
        ctx.fillStyle = tg;
        ctx.beginPath();
        ctx.moveTo(LXi, cY - CVI - 0.6);
        trace(Math.min(iT, cY - 0.3) - 0.8, 0.85, 0, false, -CVI, CIN * 0.5);
        trace(Math.min(iT, cY - 0.3) + th, 0.60, 0, true, CVI * 0.5, CIN * 0.5);
        ctx.closePath();
        ctx.fill();
        /* Zahnzwischenräume nur angedeutet */
        ctx.globalAlpha = tvis * 0.13;
        ctx.strokeStyle = '#b9a394';
        ctx.lineWidth = 0.45;
        for (var tz = -0.45; tz <= 0.5; tz += 0.3) {
          ctx.beginPath();
          ctx.moveTo(px(tz, 0), py(tz, Math.min(iT, cY - 0.3), 0.85, 0, 0) + 0.3);
          ctx.lineTo(px(tz, 0), py(tz, Math.min(iT, cY - 0.3) + th, 0.60, 0, 0) - 0.3);
          ctx.stroke();
        }
        ctx.globalAlpha = 1;
      }
      if (open > 0.45 && round < 0.5) {
        ctx.globalAlpha = Math.min(0.85, (open - 0.45) * 2.4) * (1 - round * 2);
        ctx.fillStyle = '#ab5248';
        ctx.beginPath();
        ctx.ellipse(px(0.12), iB * 0.72, hw * 0.52, Math.max(0.9, gap * 0.2), 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.globalAlpha = 1;
      }
      var ig = ctx.createLinearGradient(0, iT, 0, iT + Math.max(2, gap * 0.55));
      ig.addColorStop(0, 'rgba(20,4,2,0.38)');
      ig.addColorStop(1, 'rgba(20,4,2,0)');
      ctx.fillStyle = ig;
      ctx.fillRect(LX - 2, iT - 1, (RX - LX) + 4, gap + 2);
      ctx.restore();
    } else {
      /* geschlossener Mund: feine Lippenlinie */
      ctx.save();
      ctx.globalAlpha = 0.5 * (1 - gap);
      ctx.strokeStyle = '#7b4030';
      ctx.lineWidth = 0.75;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(LX * 0.95, cY + 0.15);
      ctx.bezierCurveTo(px(-0.4), cY + 1.5, px(0.4), cY + 1.5, RX * 0.95, cY + 0.15);
      ctx.stroke();
      ctx.restore();
    }

    /* 5 – Glanzlicht der Unterlippe */
    if (lO - iB > 2) {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(LXi, cY + CVI);
      innerBot(1);
      ctx.lineTo(LX, cY + CVL);
      lowerOuter();
      ctx.closePath();
      ctx.clip();
      ctx.globalAlpha = 0.30 * (1 - press * 0.4);
      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.ellipse(px(0.16), (iB + lO) / 2 + 0.5, hw * 0.34,
                  Math.max(0.7, (lO - iB) * 0.20), 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    /* 6 – Zähne auf der Unterlippe (f, w, v) */
    if (bite > 0.05) {
      ctx.save();
      ctx.globalAlpha = bite * 0.92;
      ctx.fillStyle = '#efe7de';
      ctx.beginPath();
      ctx.moveTo(px(-0.55), iT + 0.5);
      ctx.quadraticCurveTo(px(0), iT - 0.5, px(0.55), iT + 0.5);
      ctx.lineTo(px(0.5), iT + 2.7);
      ctx.quadraticCurveTo(px(0), iT + 3.8, px(-0.5), iT + 2.7);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    /* 7 – Silhouette leicht betonen */
    ctx.save();
    ctx.globalAlpha = 0.26;
    ctx.strokeStyle = '#cb8469';
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.moveTo(LX, cY + CVU);
    upperOuter();
    lowerOuter();
    ctx.closePath();
    ctx.stroke();
    ctx.globalAlpha = 0.16;
    ctx.strokeStyle = '#8a4b37';
    ctx.lineWidth = 0.55;
    ctx.stroke();
    ctx.restore();

    /* 8 – Mundwinkel: weiche Vertiefung plus kurze Lachfalte nach außen */
    ctx.save();
    for (var k = -1; k <= 1; k += 2) {
      var ex = (k < 0 ? LX : RX), ey = cY + 0.4;
      var rg = ctx.createRadialGradient(ex, ey, 0, ex, ey, 2.4);
      rg.addColorStop(0, 'rgba(126,68,50,0.30)');
      rg.addColorStop(1, 'rgba(120,61,44,0)');
      ctx.fillStyle = rg;
      ctx.beginPath();
      ctx.ellipse(ex, ey, 2.4, 1.8, 0, 0, Math.PI * 2);
      ctx.fill();

      var len = (k < 0 ? 2.4 : 1.8) + 1.6 * smile;
      ctx.globalAlpha = 0.18 + 0.10 * smile;
      ctx.strokeStyle = '#8a4b37';
      ctx.lineWidth = 0.85;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(ex + k * 0.4, ey - 0.3);
      ctx.quadraticCurveTo(ex + k * len * 0.62, ey - len * 0.32,
                           ex + k * len, ey - len * 0.78);
      ctx.stroke();
      ctx.globalAlpha = 1;
    }
    ctx.restore();

    ctx.restore();
  };

  /* ----------------------------------------------------------------- API */
  global.HeTecAvatar = {
    create: function (canvas, opts) { return new Avatar(canvas, opts); },
    visemeFor: visemeFor
  };
})(window);
