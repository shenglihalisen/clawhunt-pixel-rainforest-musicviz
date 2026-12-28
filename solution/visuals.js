/* visuals.js — deterministic pixel-art Canvas renderer for 「像素雨林」.
 * Scene is drawn on a 240×135 low-res buffer (pixel blocks), then blitted 4× (nearest neighbour)
 * onto the 960×540 canvas; glow + HUD text are then composited in full resolution.
 * Everything is a pure function of t (seconds); statics come from seeded LCG(20261228).
 */
(function () {
  "use strict";
  var S = window.SCORE, W = 960, H = 540, LW = 240, LH = 135, SCALE = 4;
  var BEAT = S.meta.beat_sec, BAR = S.meta.bar_sec, DURATION = S.meta.duration_sec;

  function LCG(seed) { this.s = seed >>> 0; }
  LCG.prototype.next = function () { this.s = (this.s * 1664525 + 1013904223) >>> 0; return this.s; };
  LCG.prototype.rand = function () { return this.next() / 4294967296.0; };

  var low = document.createElement("canvas");
  low.width = LW; low.height = LH;
  var lctx = low.getContext("2d");

  /* ---------- seeded pixel scenery ---------- */
  var BACK_TREES = [], FRONT_BUSH = [], MOSS = [], DROPS = [], BANDS = [];
  (function () {
    var r = new LCG(20261228), i;
    for (i = 0; i < 26; i++) BACK_TREES.push({ x: Math.floor(r.rand() * LW), w: 5 + Math.floor(r.rand() * 7), h: 18 + Math.floor(r.rand() * 26), leaf: r.rand() < 0.45 });
    for (i = 0; i < 22; i++) FRONT_BUSH.push({ x: Math.floor(r.rand() * LW), w: 8 + Math.floor(r.rand() * 14), h: 8 + Math.floor(r.rand() * 12) });
    for (i = 0; i < 46; i++) MOSS.push({ x: Math.floor(r.rand() * LW), y: 119 + Math.floor(r.rand() * 15) });
    for (i = 0; i < 38; i++) DROPS.push({ x: Math.floor(r.rand() * LW), y: r.rand() * LH, sp: 56 + r.rand() * 52, len: 2 + Math.floor(r.rand() * 3) });
    BANDS = ["#fde68a", "#fcd34d", "#fdba74", "#fb923c", "#f87171", "#f472b6", "#a78bfa", "#38bdf8"];
  })();

  /* ---------- envelopes (same rules as the spec) ---------- */
  function envOf(ev, t) {
    var u = t - ev.t;
    if (u < 0) return 0;
    if (ev.type === "pad") {
      if (u > ev.dur) return 0;
      var a = Math.min(1, u / 0.18), rr = Math.min(1, (ev.dur - u) / 0.28);
      return ev.vel * Math.max(0, Math.min(a, rr));
    }
    var d = ev.dur || 0.2;
    if (u > d) return 0;
    var x = u / d;
    return ev.vel * Math.exp(-3.0 * x) * (1 - x);
  }
  function maxEnv(list, t) { var m = 0; for (var i = 0; i < list.length; i++) { var v = envOf(list[i], t); if (v > m) m = v; } return m; }

  var EV = { pad: [], bass: [], kick: [], snare: [], hat: [], arp: [] };
  S.events.forEach(function (e) { EV[e.type].push(e); });
  (function () {
    var r = new LCG(20261229);
    EV.arp.forEach(function (e) { e.rx = 10 + Math.floor(r.rand() * 220); e.ry = 16 + Math.floor(r.rand() * 76); });
  })();

  function levels(t) {
    return { pad: maxEnv(EV.pad, t), bass: maxEnv(EV.bass, t), kick: maxEnv(EV.kick, t),
             snare: maxEnv(EV.snare, t), hat: maxEnv(EV.hat, t), arp: maxEnv(EV.arp, t) };
  }
  function audioRms(t) {
    var L = levels(t);
    return Math.sqrt(Math.pow(0.9 * L.pad, 2) + Math.pow(0.6 * L.bass, 2) + Math.pow(0.8 * L.kick, 2)
      + Math.pow(0.55 * L.snare, 2) + Math.pow(0.25 * L.hat, 2) + Math.pow(0.4 * L.arp, 2));
  }
  function bandEnv(k, t, L) {
    var v = 0.50 * L.pad * (0.60 + 0.40 * Math.sin(k * 1.1 + t * 1.6))
          + 0.85 * L.bass * (k < 3 ? 1 : 0.35)
          + 0.55 * L.arp * ((k % 2 === 0) ? 1 : 0.30)
          + 0.40 * L.snare * ((k % 2) ? 1 : 0.25)
          + 0.10 * L.hat;
    return Math.max(0, Math.min(1, v));
  }

  function px(x, y, w, h, color) { lctx.fillStyle = color; lctx.fillRect(x, y, w, h); }

  function renderLow(t, layers, L) {
    var i, x, y;
    // 1. dawn sky (pixel bands)
    var g = lctx.createLinearGradient(0, 0, 0, LH);
    g.addColorStop(0, "#0c2233"); g.addColorStop(0.45, "#11504e"); g.addColorStop(0.78, "#2b7f63"); g.addColorStop(1, "#2b7f63");
    lctx.fillStyle = g; lctx.fillRect(0, 0, LW, LH);
    // early stars (top band, seeded subset)
    for (i = 0; i < 20; i++) { var sx = (i * 97 + 31) % LW, sy = (i * 37 + 11) % 28; px(sx, sy, 1, 1, "rgba(210,235,255,0.5)"); }
    // 2. pixel sun (rises slowly over the 30 s)
    var sunX = 196, sunY = Math.round(54 - 15 * (t / DURATION));
    for (y = -15; y <= 15; y++) for (x = -15; x <= 15; x++) {
      var d2 = x * x + y * y;
      if (d2 <= 100) px(sunX + x, sunY + y, 1, 1, "#ffe07a");
      else if (d2 <= 190) px(sunX + x, sunY + y, 1, 1, "rgba(255,224,122,0.35)");
    }
    // 3. far tree line (silhouette)
    for (i = 0; i < BACK_TREES.length; i++) {
      var tr = BACK_TREES[i];
      px(tr.x, 108 - tr.h, tr.w, tr.h, "#0e3a34");
      if (tr.leaf) px(tr.x - 2, 108 - tr.h - 2, tr.w + 4, 3, "#0b312c");
    }
    px(0, 108, LW, 2, "#0b312c");
    // 4. ground + moss speckles
    px(0, 110, LW, LH - 110, "#123f33");
    for (i = 0; i < MOSS.length; i++) px(MOSS[i].x, MOSS[i].y, 1, 1, "#1b5a48");
    // 5. pixel spectrum bars
    if (layers.spectrum !== false) {
      for (i = 0; i < 8; i++) {
        var e = bandEnv(i, t, L);
        var bh = Math.round(3 + 30 * e);
        px(24 + i * 24, 118 - bh, 18, bh, BANDS[i]);
        px(24 + i * 24, 118 - bh, 18, 1, "rgba(255,255,255,0.45)");
      }
      px(24, 118, 8 * 24 - 6, 1, "rgba(255,255,255,0.12)");
    }
    // 6. rain drops
    if (layers.rain !== false) {
      for (i = 0; i < DROPS.length; i++) {
        var dr = DROPS[i];
        var dy = Math.floor((dr.y + t * dr.sp) % (LH + 6) - 3);
        px(dr.x, dy, 1, dr.len, "rgba(200,240,255,0.45)");
      }
    }
    // 7. kick: pixel burst ring around the centre (120, 74)
    for (i = 0; i < EV.kick.length; i++) {
      var k = EV.kick[i], age = t - k.t;
      if (age >= 0 && age <= 0.7) {
        var p = age / 0.7, R = 6 + 52 * p;
        for (var a = 0; a < 44; a++) {
          var ang = a / 44 * Math.PI * 2;
          var qx = Math.round(120 + Math.cos(ang) * R), qy = Math.round(74 + Math.sin(ang) * R * 0.72);
          if (qx >= 0 && qx < LW - 1 && qy >= 0 && qy < LH - 1) px(qx, qy, 2, 2, "rgba(255,235,140," + (0.55 * (1 - p)).toFixed(3) + ")");
        }
      }
    }
    // 8. snare: brief splash line on the water/ground edge
    if (L.snare > 0.01) px(0, 117, LW, 2, "rgba(255,255,255," + (0.14 * L.snare).toFixed(3) + ")");
    // 9. arp fireflies (layer ripple = 萤火)
    if (layers.ripple !== false) {
      for (i = 0; i < EV.arp.length; i++) {
        var ar = EV.arp[i], ag = t - ar.t;
        if (ag >= 0 && ag <= 0.55) {
          var q = ag / 0.55;
          var fx = ar.rx, fy = Math.round(ar.ry - 12 * q), al = (1 - q);
          px(fx - 1, fy, 3, 1, "rgba(234,255,143," + (0.85 * al).toFixed(3) + ")");
          px(fx, fy - 1, 1, 3, "rgba(234,255,143," + (0.85 * al).toFixed(3) + ")");
          px(fx, fy, 1, 1, "rgba(255,255,255," + (0.95 * al).toFixed(3) + ")");
        }
      }
    }
    // 10. front bushes (always on top of the floor)
    for (i = 0; i < FRONT_BUSH.length; i++) {
      var fb = FRONT_BUSH[i];
      px(fb.x, LH - fb.h, fb.w, fb.h, "#082622");
      px(fb.x + 1, LH - fb.h - 1, Math.max(2, fb.w - 3), 2, "#0a2f2a");
    }
  }

  function renderFrame(ctx, t, layers) {
    t = Math.max(0, Math.min(DURATION, t));
    layers = layers || {};
    var L = levels(t);
    renderLow(t, layers, L);
    // blit 4× (nearest neighbour → crisp pixels)
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(low, 0, 0, LW, LH, 0, 0, W, H);
    ctx.imageSmoothingEnabled = true;
    // city/haze glow: additive, follows the mix energy (keeps mean luminance in step with audio RMS)
    var mix = Math.max(0, Math.min(1, audioRms(t) / 0.9));
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    var hz = ctx.createRadialGradient(480, 300, 24, 480, 300, 580);
    hz.addColorStop(0, "rgba(255,226,150," + (0.30 * mix).toFixed(4) + ")");
    hz.addColorStop(0.55, "rgba(180,235,170," + (0.12 * mix).toFixed(4) + ")");
    hz.addColorStop(1, "rgba(160,220,160,0)");
    ctx.fillStyle = hz; ctx.fillRect(0, 0, W, H);
    ctx.restore();
    // HUD text (full resolution, part of the frame)
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    ctx.font = '700 15px "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.fillStyle = "rgba(236,244,255,0.94)";
    ctx.fillText("像素雨林 · PIXEL RAINFOREST", 26, 30);
    ctx.font = '600 12px Consolas, "Courier New", monospace';
    ctx.fillStyle = "rgba(176,206,196,0.85)";
    ctx.fillText(S.meta.bpm + " BPM · C major", 26, 52);
    var bar = Math.min(S.meta.bars, Math.floor(t / BAR) + 1);
    var beatIdx = Math.floor(t / BEAT) % 4;
    ctx.textAlign = "right";
    ctx.font = '600 13px Consolas, "Courier New", monospace';
    ctx.fillStyle = "rgba(200,220,236,0.88)";
    ctx.fillText("T+" + t.toFixed(3) + "s · 小节 " + bar + "/" + S.meta.bars + " · 拍 " + (beatIdx + 1), W - 24, 30);
    var i;
    for (i = 0; i < 4; i++) {
      ctx.beginPath(); ctx.arc(W - 40 - (3 - i) * 22, H - 26, 6, 0, Math.PI * 2);
      ctx.fillStyle = i === beatIdx ? "rgba(253,230,138,0.95)" : "rgba(255,255,255,0.22)";
      ctx.fill();
    }
  }

  function frameStats(ctx) {
    var d = ctx.getImageData(0, 0, W, H).data;
    var h = 0x811c9dc5 >>> 0, sum = 0, n = 0;
    for (var i = 0; i < d.length; i += 44) {
      var r = d[i], g = d[i + 1], b = d[i + 2];
      sum += 0.2126 * r + 0.7152 * g + 0.0722 * b;
      h ^= r; h = Math.imul(h, 16777619) >>> 0;
      h ^= g; h = Math.imul(h, 16777619) >>> 0;
      h ^= b; h = Math.imul(h, 16777619) >>> 0;
      n++;
    }
    return { lum: sum / n / 255, hash: ("00000000" + h.toString(16)).slice(-8) };
  }

  window.MVVIS = { W: W, H: H, LW: LW, LH: LH, renderFrame: renderFrame, audioRms: audioRms, levels: levels, frameStats: frameStats,
                   envOf: envOf, EV: EV, bandEnv: bandEnv, BEAT: BEAT, BAR: BAR, DURATION: DURATION };
})();
