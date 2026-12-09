// Ride explorer: camera frames, radar and GNSS/INS on one timeline. Data comes from data.js (build_data.py).
'use strict';
const RIDE = window.RIDE;
const T0 = RIDE.t0;
const INS = RIDE.ins;
const FRAMES = RIDE.frames.map(([i, t, f]) => ({ i, t, f }));
const RADAR = RIDE.radar.map(r => ({ t: r.t, d: r.d.map(([id, r_, rcs, n, age, tu]) => ({ id, r: r_, rcs, n, age, tu })) }));
const TRACK_IDS = [...new Set(RADAR.flatMap(r => r.d.map(d => d.id)))].sort((a, b) => a - b);
const IMG_W = 1280, IMG_H = 720;
const NOMINAL_F = 18.5e-3 / 4.35e-6;   // 4.3 x 4.3 mm lens over 4.35 um pixels, in px
const GAUGE = 1.435;
const $ = id => document.getElementById(id);
const sec = tms => (tms - T0) / 1000;

// ---------- state ----------
const DEFAULTS = { f: Math.round(NOMINAL_F), h: 2.4, pitch: 0, yaw: 0, roll: 0, radarOff: 0, frameOff: 0, rangeOff: 0 };
const S = {
  cur: 0, playing: false, rate: 1, hoverT: null,
  view: null, full: [sec(Math.min(INS.t[0], FRAMES[0].t, RADAR[0].t)), sec(Math.max(INS.t[INS.t.length - 1], FRAMES[FRAMES.length - 1].t, RADAR[RADAR.length - 1].t))],
  cal: Object.assign({}, DEFAULTS, JSON.parse(localStorage.getItem('rideExplorerCal') || '{}')),
  hidden: new Set(), logRange: false, guides: true, pins: [],
};
S.view = S.full.slice();

// ---------- helpers ----------
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const trackColor = id => css('--s' + ((TRACK_IDS.indexOf(id) % 8) + 1));
function bisect(arr, x) { let lo = 0, hi = arr.length; while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] <= x) lo = m + 1; else hi = m; } return lo; } // first index with arr[i] > x
function interp(key, tms) {
  const t = INS.t, v = INS[key], i = bisect(t, tms);
  if (i <= 0) return v[0];
  if (i >= t.length) return v[t.length - 1];
  const a = (tms - t[i - 1]) / (t[i] - t[i - 1]);
  if (key === 'hdg') { let d = v[i] - v[i - 1]; if (d > 180) d -= 360; if (d < -180) d += 360; return (v[i - 1] + a * d + 360) % 360; }
  return v[i - 1] + a * (v[i] - v[i - 1]);
}
const odoAt = tms => interp('odo', tms);
const MEAN_PITCH = INS.pitch.reduce((a, b) => a + b, 0) / INS.pitch.length;
function frameEff(fr) { return fr.t + S.cal.frameOff; }
function radarInEffect(tEff) {
  let k = -1;
  for (let i = 0; i < RADAR.length; i++) { if (RADAR[i].t + S.cal.radarOff <= tEff) k = i; else break; }
  return k;
}
function propagated(d, tEff) { return d.r - (odoAt(tEff) - odoAt(d.tu + S.cal.radarOff)); }
function niceTicks(lo, hi, n) {
  const span = hi - lo; if (!(span > 0)) return [lo];
  const step0 = span / n, mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 5, 10].map(m => m * mag).find(s => s >= step0);
  const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
}
function fmtUTC(tms) { return new Date(tms).toISOString().slice(11, 23); }
function nearestFrame(tSec) {
  const tms = tSec * 1000 + T0; let best = 0, bd = Infinity;
  for (let i = 0; i < FRAMES.length; i++) { const d = Math.abs(FRAMES[i].t - tms); if (d < bd) { bd = d; best = i; } }
  return best;
}
function setupCanvas(cv, cssH) {
  const dpr = window.devicePixelRatio || 1, w = cv.clientWidth;
  if (cssH) cv.style.height = cssH + 'px';
  const h = cv.clientHeight;
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
  const ctx = cv.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); return { ctx, w, h };
}
const tip = $('tip');
function showTip(html, ev) { tip.innerHTML = html; tip.style.display = 'block';
  const r = tip.getBoundingClientRect(); let x = ev.clientX + 14, y = ev.clientY + 14;
  if (x + r.width > innerWidth - 4) x = ev.clientX - r.width - 14; if (y + r.height > innerHeight - 4) y = ev.clientY - r.height - 14;
  tip.style.left = x + 'px'; tip.style.top = y + 'px'; }
function hideTip() { tip.style.display = 'none'; }
const sw = (id, hollow) => `<span class="sw${hollow ? ' hollow' : ''}" style="background:${trackColor(id)};border-color:${trackColor(id)}"></span>`;

let raf = 0; function render() { if (!raf) raf = requestAnimationFrame(() => { raf = 0; drawAll(); }); }

// ---------- images ----------
const imgCache = new Map(); let lastImg = null;
function getImg(i) {
  if (i < 0 || i >= FRAMES.length) return null;
  let im = imgCache.get(i);
  if (!im) { im = new Image(); im.onload = render; im.src = '../../' + FRAMES[i].f; imgCache.set(i, im);
    if (imgCache.size > 80) { for (const k of imgCache.keys()) { if (Math.abs(k - S.cur) > 30) imgCache.delete(k); if (imgCache.size <= 60) break; } } }
  return im;
}

// ---------- camera ----------
const cam = $('cam'), camWrap = $('camWrap');
const camView = { z: 1, ox: 0, oy: 0 };   // zoom and top-left visible image coordinate
function camPitchDeg(fr) {
  let p = S.cal.pitch;
  if ($('ovInsPitch').checked) p -= interp('pitch', frameEff(fr)) - MEAN_PITCH;  // nose up -> camera looks up
  return p;
}
function project(R, X, fr) {   // point on the rail plane, R ahead, X right of the camera -> image px (or null)
  const th = camPitchDeg(fr) * Math.PI / 180, f = S.cal.f, h = S.cal.h;
  const yc = h * Math.cos(th) - R * Math.sin(th), zc = h * Math.sin(th) + R * Math.cos(th);
  if (zc <= 0.5) return null;
  let u = f * X / zc, v = f * yc / zc;
  const ro = S.cal.roll * Math.PI / 180, c = Math.cos(ro), s = Math.sin(ro);
  return [IMG_W / 2 + S.cal.yaw + c * u - s * v, IMG_H / 2 + s * u + c * v];
}
function drawCam() {
  const { ctx, w, h } = setupCanvas(cam);
  const base = w / IMG_W, s = base * camView.z;
  const toS = ([x, y]) => [(x - camView.ox) * s, (y - camView.oy) * s];
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h);
  const fr = FRAMES[S.cur]; const im = getImg(S.cur);
  for (let k = 1; k <= 8; k++) getImg(S.cur + k);  // preload
  const show = im && im.complete && im.naturalWidth ? im : lastImg;
  if (show) { ctx.imageSmoothingEnabled = camView.z < 3; ctx.drawImage(show, -camView.ox * s, -camView.oy * s, IMG_W * s, IMG_H * s); if (show === im) lastImg = im; }
  const tEff = frameEff(fr);
  if (window.RAILS && $('ovRailMask').checked) {
    const m = railMask(S.cur);
    if (m) { ctx.imageSmoothingEnabled = camView.z < 3; ctx.drawImage(m, -camView.ox * s, -camView.oy * s, IMG_W * s, IMG_H * s); }
  }
  if (window.RAILS && $('ovRailRef').checked) {
    const pts = RAILS.frames[fr.i] || [];
    for (const [sm, u, v, st] of pts) {
      const [x, y] = toS([u, v]); if (x < -5 || y < -5 || x > w + 5 || y > h + 5) continue;
      ctx.beginPath(); ctx.arc(x, y, Math.max(1.5, Math.min(4, 2 * camView.z / 2)), 0, 7);
      if (st === 1) { ctx.fillStyle = '#00e0b0'; ctx.fill(); }
      else { ctx.strokeStyle = st === 0 ? '#ff5a5a' : '#ffb020'; ctx.lineWidth = 1.5; ctx.stroke(); }
    }
  }
  ctx.font = '11px system-ui, sans-serif'; ctx.textBaseline = 'middle'; ctx.lineWidth = 1.5;
  if ($('ovHorizon').checked) {
    const a = project(1e6, -1e4, fr), b = project(1e6, 1e4, fr);
    ctx.strokeStyle = 'rgba(255,255,255,.45)'; ctx.setLineDash([6, 6]);
    if (a && b) { const A = toS(a), B = toS(b); ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0], B[1]); ctx.stroke(); }
    ctx.setLineDash([]);
    const c = toS([IMG_W / 2 + S.cal.yaw, IMG_H / 2]);
    ctx.beginPath(); ctx.moveTo(c[0] - 8, c[1]); ctx.lineTo(c[0] + 8, c[1]); ctx.moveTo(c[0], c[1] - 8); ctx.lineTo(c[0], c[1] + 8); ctx.stroke();
  }
  if ($('ovTicks').checked) {
    ctx.strokeStyle = 'rgba(255,255,255,.75)'; ctx.fillStyle = 'rgba(255,255,255,.85)';
    let lastY = Infinity;
    for (const R of [10, 20, 30, 50, 75, 100, 150, 200, 300, 400, 600, 800, 1000]) {
      const a = project(R, -GAUGE / 2, fr), b = project(R, GAUGE / 2, fr); if (!a || !b) continue;
      const A = toS(a), B = toS(b); if (A[1] < -20 || A[1] > h + 20) continue;
      const half = Math.max(4, (B[0] - A[0]) / 2), mid = (A[0] + B[0]) / 2;
      ctx.beginPath(); ctx.moveTo(mid - half - 4, A[1]); ctx.lineTo(mid + half + 4, B[1]); ctx.stroke();
      if (lastY - B[1] >= 12) { ctx.textAlign = 'left'; ctx.fillText(R + ' m', mid + half + 8, B[1]); lastY = B[1]; }
    }
  }
  let info = '';
  if ($('ovRadar').checked) {
    const k = radarInEffect(tEff);
    if (k >= 0) {
      for (const d of RADAR[k].d) {
        if (S.hidden.has(d.id)) continue;
        const r = ($('ovProp').checked ? propagated(d, tEff) : d.r) - S.cal.rangeOff;
        const a = project(r, -GAUGE / 2 - 1.2, fr), b = project(r, GAUGE / 2 + 1.2, fr); if (!a || !b) continue;
        const A = toS(a), B = toS(b), mid = (A[0] + B[0]) / 2, half = Math.max(14, (B[0] - A[0]) / 2);
        const col = trackColor(d.id), stale = d.tu !== RADAR[k].t;
        ctx.strokeStyle = col; ctx.lineWidth = 2.5; ctx.setLineDash(stale ? [4, 3] : []);
        ctx.beginPath(); ctx.moveTo(mid - half, A[1] - 6); ctx.lineTo(mid - half, A[1]); ctx.lineTo(mid + half, B[1]); ctx.lineTo(mid + half, B[1] - 6); ctx.stroke();
        ctx.setLineDash([]);
        const label = `T${d.id} ${r.toFixed(0)} m`;
        ctx.textAlign = 'right'; ctx.fillStyle = 'rgba(0,0,0,.6)';
        const tw = ctx.measureText(label).width; ctx.fillRect(mid - half - tw - 10, A[1] - 8, tw + 6, 16);
        ctx.fillStyle = '#fff'; ctx.fillText(label, mid - half - 6, A[1]);
      }
    }
  }
  ctx.lineWidth = 1;
  $('camTitle').textContent = `frame ${fr.i} / ${FRAMES.length - 1} · ${FRAMES[S.cur].f.split('/').pop()}`;
  const reach = window.RAILS && RAILS.reach[fr.i];
  $('camInfo').textContent = `zoom ${camView.z.toFixed(1)}× · pitch ${camPitchDeg(fr).toFixed(2)}° · f ${S.cal.f} px` +
    (window.RAILS ? ` · rail found continuously to ${reach != null ? reach + ' m' : '—'}` : '');
}
// rail-track score PNG (grey 0-255) -> translucent tinted canvas, cached per frame
const maskCache = new Map();
function railMask(i) {
  let e = maskCache.get(i);
  if (!e) {
    e = { img: new Image(), cv: null }; maskCache.set(i, e);
    e.img.onload = () => {
      const c = document.createElement('canvas'); c.width = IMG_W; c.height = IMG_H; const x = c.getContext('2d');
      x.drawImage(e.img, 0, 0); const d = x.getImageData(0, 0, IMG_W, IMG_H), p = d.data;
      for (let k = 0; k < p.length; k += 4) { const a = p[k]; p[k] = 0; p[k + 1] = 230; p[k + 2] = 255; p[k + 3] = a >= 128 ? 110 : a * 0.35; }
      x.putImageData(d, 0, 0); e.cv = c; render(); };
    e.img.src = RAILS.seg_dir + '/rail/' + FRAMES[i].f.split('/').pop().replace('.jpg', '.png');
    if (maskCache.size > 40) for (const k of maskCache.keys()) { if (Math.abs(k - S.cur) > 15) maskCache.delete(k); if (maskCache.size <= 30) break; }
  }
  return e.cv;
}
if (window.RAILS) {
  const c = RAILS.calibration;
  $('railHint').innerHTML = `Rail reference: the path the train drives later (INS), projected with the calibration fitted on 30–100 m ` +
    `(yaw ${c.yaw_deg.toFixed(2)}°, pitch ${c.pitch_deg.toFixed(2)}°, roll ${c.roll_deg.toFixed(2)}°, lateral ${c.lateral_offset_m.toFixed(2)} m). ` +
    `<span style="color:#00b894">●</span> mask centre within ${RAILS.tol_m} m · <span style="color:#ec4647">○</span> nearest mask run further off · <span style="color:#f2a600">○</span> no mask in that row. Cyan tint: Mask2Former "Rail Track" score.`;
  $('useFit').onclick = () => {
    const set = (k, v) => { const i = document.querySelector(`#calib input[data-key="${k}"]`); i.value = v; i.dispatchEvent(new Event('input')); };
    set('f', Math.round(c.focal_px)); set('h', c.height_m);
    set('pitch', c.pitch_deg); set('roll', c.roll_deg); set('yaw', Math.round(-S.cal.f * Math.tan(c.yaw_deg * Math.PI / 180)));
    $('ovInsPitch').checked = !!c.ins_attitude; render(); };
  for (const id of ['ovRailMask', 'ovRailRef']) $(id).addEventListener('change', render);
} else document.querySelectorAll('.railOpt').forEach(el => el.style.display = 'none');
(function camInteraction() {
  let drag = null;
  camWrap.addEventListener('wheel', ev => {
    ev.preventDefault(); const r = cam.getBoundingClientRect(); const s = cam.clientWidth / IMG_W * camView.z;
    const ix = camView.ox + (ev.clientX - r.left) / s, iy = camView.oy + (ev.clientY - r.top) / s;
    camView.z = Math.min(40, Math.max(1, camView.z * Math.pow(1.0015, -ev.deltaY)));
    const s2 = cam.clientWidth / IMG_W * camView.z;
    camView.ox = ix - (ev.clientX - r.left) / s2; camView.oy = iy - (ev.clientY - r.top) / s2; clampCam(); render();
  }, { passive: false });
  camWrap.addEventListener('mousedown', ev => { drag = { x: ev.clientX, y: ev.clientY, ox: camView.ox, oy: camView.oy }; camWrap.classList.add('drag'); });
  addEventListener('mousemove', ev => { if (!drag) return; const s = cam.clientWidth / IMG_W * camView.z;
    camView.ox = drag.ox - (ev.clientX - drag.x) / s; camView.oy = drag.oy - (ev.clientY - drag.y) / s; clampCam(); render(); });
  addEventListener('mouseup', () => { drag = null; camWrap.classList.remove('drag'); });
  camWrap.addEventListener('dblclick', () => { camView.z = 1; camView.ox = camView.oy = 0; render(); });
  camWrap.addEventListener('mousemove', ev => {
    const r = cam.getBoundingClientRect(), s = cam.clientWidth / IMG_W * camView.z;
    const ix = camView.ox + (ev.clientX - r.left) / s, iy = camView.oy + (ev.clientY - r.top) / s;
    // flat-ground range of the pixel under the cursor, for reading off distances
    const th = camPitchDeg(FRAMES[S.cur]) * Math.PI / 180, f = S.cal.f, h = S.cal.h;
    const ro = -S.cal.roll * Math.PI / 180, du = ix - IMG_W / 2 - S.cal.yaw, dv = iy - IMG_H / 2;
    const v = Math.sin(ro) * du + Math.cos(ro) * dv;   // undo roll
    const a = Math.atan2(v, f) + th; const R = a > 0 ? h / Math.tan(a) : Infinity;
    showTip(`pixel ${ix.toFixed(0)}, ${iy.toFixed(0)}<br>flat-ground range ${isFinite(R) ? R.toFixed(1) + ' m' : 'above horizon'}`, ev);
  });
  camWrap.addEventListener('mouseleave', hideTip);
})();
function clampCam() { const vw = IMG_W / camView.z, vh = IMG_H / camView.z;
  camView.ox = Math.min(Math.max(0, camView.ox), IMG_W - vw); camView.oy = Math.min(Math.max(0, camView.oy), IMG_H - vh); }

// ---------- calibration controls ----------
const CAL_DEFS = [
  ['f', 'focal length', 2500, 7000, 1, 'px'], ['h', 'camera height', 1.5, 4, 0.001, 'm'], ['pitch', 'pitch (down +)', -3, 3, 0.01, '°'],
  ['yaw', 'yaw offset', -300, 300, 1, 'px'], ['roll', 'roll', -3, 3, 0.01, '°'],
  ['rangeOff', 'radar ahead of camera', -15, 15, 0.5, 'm'],
  ['radarOff', 'radar clock offset', -2000, 2000, 10, 'ms'], ['frameOff', 'frame time offset', -1000, 1000, 10, 'ms'],
];
(function buildCal() {
  const box = $('calib');
  for (const [k, label, lo, hi, st, unit] of CAL_DEFS) {
    const l = document.createElement('label'); l.textContent = label;
    const inp = document.createElement('input'); Object.assign(inp, { type: 'range', min: lo, max: hi, step: st, value: S.cal[k] });
    const o = document.createElement('output'); o.className = 'num';
    const upd = () => { o.textContent = (+S.cal[k]).toFixed(st < 0.1 ? 2 : st < 1 ? 1 : 0) + ' ' + unit; };
    inp.addEventListener('input', () => { S.cal[k] = +inp.value; upd();
      if (k === 'radarOff') { RANGE_PTS = radarPoints(d => d.r); RCS_PTS = radarPoints(d => d.rcs); } localStorage.setItem('rideExplorerCal', JSON.stringify(S.cal)); render(); });
    inp.dataset.key = k; upd(); box.append(l, inp, o);
  }
  const rb = document.createElement('button'); rb.textContent = 'Reset calibration and offsets';
  rb.style.gridColumn = '1 / -1'; rb.style.justifySelf = 'start';
  rb.onclick = () => { Object.assign(S.cal, DEFAULTS); localStorage.removeItem('rideExplorerCal');
    box.querySelectorAll('input').forEach(i => { i.value = S.cal[i.dataset.key]; i.dispatchEvent(new Event('input')); }); };
  box.append(rb);
})();
for (const id of ['ovRadar', 'ovProp', 'ovTicks', 'ovHorizon', 'ovInsPitch']) $(id).addEventListener('change', render);

// ---------- map ----------
const map = $('map');
const mapView = { cx: 0, cy: 0, scale: 1, init: false };
function mapFit(w, h) {
  const xs = INS.x, ys = INS.y, x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  mapView.cx = (x0 + x1) / 2; mapView.cy = (y0 + y1) / 2; mapView.scale = 0.9 * Math.min(w / Math.max(1, x1 - x0), h / Math.max(1, y1 - y0)); mapView.init = true;
}
function pathPointAtOdo(o) {
  const od = INS.odo; if (o < od[0] || o > od[od.length - 1]) return null;
  const i = Math.max(1, bisect(od, o)); const a = od[i] === od[i - 1] ? 0 : (o - od[i - 1]) / (od[i] - od[i - 1]);
  return [INS.x[i - 1] + a * (INS.x[i] - INS.x[i - 1]), INS.y[i - 1] + a * (INS.y[i] - INS.y[i - 1])];
}
function drawMap() {
  const { ctx, w, h } = setupCanvas(map); if (!mapView.init) mapFit(w, h);
  const P = (x, y) => [w / 2 + (x - mapView.cx) * mapView.scale, h / 2 - (y - mapView.cy) * mapView.scale];
  ctx.fillStyle = css('--surface-1'); ctx.fillRect(0, 0, w, h);
  // scale bar
  const target = 80 / mapView.scale, mag = Math.pow(10, Math.floor(Math.log10(target)));
  const step = [5, 2, 1].map(m => m * mag).find(s => s <= target);
  ctx.strokeStyle = css('--text-secondary'); ctx.fillStyle = css('--text-secondary'); ctx.lineWidth = 1; ctx.font = '11px system-ui';
  ctx.beginPath(); ctx.moveTo(10, h - 12); ctx.lineTo(10 + step * mapView.scale, h - 12); ctx.stroke(); ctx.textBaseline = 'bottom'; ctx.fillText(step + ' m', 10, h - 15);
  ctx.textBaseline = 'top'; ctx.fillText('N ↑', w - 30, 6);
  const fr = FRAMES[S.cur], tEff = frameEff(fr), iNow = bisect(INS.t, tEff);
  ctx.lineWidth = 2; ctx.lineJoin = 'round';
  for (const [from, to, col] of [[0, INS.t.length, css('--path')], [0, iNow, css('--path-done')]]) {
    ctx.strokeStyle = col; ctx.beginPath();
    for (let i = from; i < to; i++) { const [x, y] = P(INS.x[i], INS.y[i]); i === from ? ctx.moveTo(x, y) : ctx.lineTo(x, y); } ctx.stroke();
  }
  // radar targets along the later path
  const k = radarInEffect(tEff), oNow = odoAt(tEff);
  if (k >= 0) for (const d of RADAR[k].d) {
    if (S.hidden.has(d.id)) continue;
    const p = pathPointAtOdo(oNow + propagated(d, tEff)); if (!p) continue;
    const [x, y] = P(p[0], p[1]); ctx.fillStyle = trackColor(d.id); ctx.strokeStyle = css('--surface-1'); ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(x, y, 5, 0, 7); ctx.fill(); ctx.stroke();
    ctx.fillStyle = css('--text-primary'); ctx.textBaseline = 'middle'; ctx.fillText('T' + d.id, x + 8, y);
  }
  const [cx, cy] = P(interp('x', tEff), interp('y', tEff)), hd = interp('hdg', tEff) * Math.PI / 180;
  ctx.fillStyle = css('--cursor'); ctx.strokeStyle = css('--surface-1'); ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(cx + 11 * Math.sin(hd), cy - 11 * Math.cos(hd));
  ctx.lineTo(cx + 6 * Math.sin(hd + 2.4), cy - 6 * Math.cos(hd + 2.4)); ctx.lineTo(cx + 6 * Math.sin(hd - 2.4), cy - 6 * Math.cos(hd - 2.4)); ctx.closePath(); ctx.fill(); ctx.stroke();
}
(function mapInteraction() {
  let drag = null;
  map.addEventListener('wheel', ev => { ev.preventDefault(); const r = map.getBoundingClientRect();
    const mx = ev.clientX - r.left - map.clientWidth / 2, my = ev.clientY - r.top - map.clientHeight / 2;
    const wx = mapView.cx + mx / mapView.scale, wy = mapView.cy - my / mapView.scale;
    mapView.scale *= Math.pow(1.0015, -ev.deltaY); mapView.cx = wx - mx / mapView.scale; mapView.cy = wy + my / mapView.scale; render(); }, { passive: false });
  map.addEventListener('mousedown', ev => { drag = { x: ev.clientX, y: ev.clientY, cx: mapView.cx, cy: mapView.cy, moved: false }; });
  addEventListener('mousemove', ev => { if (!drag) return; const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true; mapView.cx = drag.cx - dx / mapView.scale; mapView.cy = drag.cy + dy / mapView.scale; if (drag.moved) render(); });
  addEventListener('mouseup', ev => {
    if (drag && !drag.moved && ev.target === map) {
      const r = map.getBoundingClientRect(), wx = mapView.cx + (ev.clientX - r.left - map.clientWidth / 2) / mapView.scale,
        wy = mapView.cy - (ev.clientY - r.top - map.clientHeight / 2) / mapView.scale;
      let best = 0, bd = Infinity; for (let i = 0; i < INS.t.length; i++) { const d = (INS.x[i] - wx) ** 2 + (INS.y[i] - wy) ** 2; if (d < bd) { bd = d; best = i; } }
      seek(nearestFrame(sec(INS.t[best])));
    }
    drag = null; });
  map.addEventListener('dblclick', () => { mapView.init = false; render(); });
})();

// ---------- side tables ----------
function drawSide() {
  const fr = FRAMES[S.cur], tEff = frameEff(fr), k = radarInEffect(tEff);
  if (k < 0) { $('radarTable').innerHTML = '<div class="empty">No radar report yet.</div>'; $('radarAge').textContent = ''; }
  else {
    const rep = RADAR[k];
    $('radarAge').textContent = `report ${((tEff - rep.t - S.cal.radarOff) / 1000).toFixed(2)} s before this frame`;
    if (!rep.d.length) $('radarTable').innerHTML = '<div class="empty">Report has no detections.</div>';
    else $('radarTable').innerHTML = '<table class="num"><tr><th>track</th><th>range</th><th>now*</th><th>RCS dBsm</th><th>count</th><th>age s</th><th>measured</th></tr>' +
      rep.d.map(d => { const stale = d.tu !== rep.t; return `<tr${S.hidden.has(d.id) ? ' style="opacity:.4"' : ''}><td>${sw(d.id, stale)}T${d.id}</td><td>${d.r.toFixed(1)}</td><td>${propagated(d, tEff).toFixed(1)}</td><td>${d.rcs.toFixed(1)}</td><td>${d.n}</td><td>${d.age.toFixed(1)}</td><td>${((tEff - d.tu - S.cal.radarOff) / 1000).toFixed(2)} s ago${stale ? ' (stale)' : ''}</td></tr>`; }).join('') +
      '</table><div class="hint">* range minus the train\'s travel since the measurement (a still object). Hollow / stale: the report repeats an older measurement.</div>';
  }
  const v = key => interp(key, tEff);
  const rows = [['UTC (frame)', fmtUTC(fr.t)], ['speed', v('spd').toFixed(2) + ' m/s (' + (v('spd') * 3.6).toFixed(1) + ' km/h)'],
    ['travelled', v('odo').toFixed(1) + ' m'], ['heading', v('hdg').toFixed(2) + '°'], ['pitch / roll', v('pitch').toFixed(2) + '° / ' + v('roll').toFixed(2) + '°'],
    ['altitude', v('alt').toFixed(2) + ' m'], ['lat / lon', v('lat').toFixed(7) + ', ' + v('lon').toFixed(7)],
    ['σ lat / lon', v('slat').toFixed(3) + ' / ' + v('slon').toFixed(3) + ' m'], ['σ heading', v('shdg').toFixed(3) + '°'],
    ['fix', Object.entries(RIDE.ins_fix).map(([k_, n]) => `${k_} (${n})`).join(', ')]];
  $('insList').innerHTML = rows.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('');
}

// ---------- time charts ----------
const ML = 56, MR = 14, MT = 8, MB = 18;
const CHARTS = [];
function radarPoints(field) {
  const pts = [];
  for (const rep of RADAR) for (const d of rep.d) pts.push({ t: sec(rep.t + S.cal.radarOff), v: field(d), id: d.id, stale: d.tu !== rep.t, d, rep });
  return pts;
}
function makeChart(def) {
  const wrap = document.createElement('div'); wrap.className = 'chart';
  const head = document.createElement('div'); head.className = 'chartHead';
  head.innerHTML = `<b>${def.title}</b><span class="hint">${def.unit}</span>`;
  if (def.legend) { const lg = document.createElement('div'); lg.className = 'legend'; head.append(lg); def.legendEl = lg; }
  if (def.extra) head.append(def.extra());
  const cv = document.createElement('canvas'); wrap.append(head, cv); $('charts').append(wrap);
  def.cv = cv; CHARTS.push(def);
  let down = null;
  const tAt = ev => { const r = cv.getBoundingClientRect(); return S.view[0] + (ev.clientX - r.left - ML) / (r.width - ML - MR) * (S.view[1] - S.view[0]); };
  cv.addEventListener('mousedown', ev => { down = { x: ev.clientX, t: tAt(ev) }; });
  cv.addEventListener('mousemove', ev => {
    S.hoverT = tAt(ev); if (down) def.brush = [down.t, S.hoverT];
    const html = def.hover ? def.hover(ev) : null; html ? showTip(html, ev) : hideTip(); render(); });
  cv.addEventListener('mouseleave', () => { S.hoverT = null; hideTip(); render(); });
  addEventListener('mouseup', ev => {
    if (!down) return; const t1 = tAt(ev), moved = Math.abs(ev.clientX - down.x) > 4;
    if (moved) { const a = Math.min(down.t, t1), b = Math.max(down.t, t1); if (b - a > 0.2) S.view = [a, b]; }
    else if (ev.target === cv) { if (ev.shiftKey && def.pin) def.pin(ev); else seek(nearestFrame(t1)); }
    down = null; def.brush = null; render(); });
  cv.addEventListener('dblclick', () => { S.view = S.full.slice(); render(); });
}
function chartFrame(def) {
  const { ctx, w, h } = setupCanvas(def.cv, def.height);
  const pw = w - ML - MR, ph = h - MT - MB;
  const X = t => ML + (t - S.view[0]) / (S.view[1] - S.view[0]) * pw;
  const [y0, y1] = def.yDomain(); const log = def.log && def.log();
  const Y = log ? v => MT + ph - (Math.log10(Math.max(v, 1)) - Math.log10(Math.max(y0, 1))) / (Math.log10(y1) - Math.log10(Math.max(y0, 1))) * ph
    : v => MT + ph - (v - y0) / (y1 - y0) * ph;
  ctx.fillStyle = css('--surface-1'); ctx.fillRect(0, 0, w, h);
  ctx.font = '11px system-ui, sans-serif'; ctx.fillStyle = css('--text-secondary'); ctx.strokeStyle = css('--grid'); ctx.lineWidth = 1;
  const yt = log ? [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000].filter(v => v >= y0 && v <= y1) : niceTicks(y0, y1, Math.max(4, Math.floor(ph / 28)));
  ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
  for (const v of yt) { const y = Math.round(Y(v)) + .5; ctx.beginPath(); ctx.moveTo(ML, y); ctx.lineTo(w - MR, y); ctx.stroke(); ctx.fillText(String(v), ML - 6, y); }
  ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  for (const t of niceTicks(S.view[0], S.view[1], Math.max(3, Math.floor(pw / 80)))) { const x = X(t); ctx.fillText(t + ' s', x, MT + ph + 4); }
  ctx.strokeStyle = css('--axis'); ctx.beginPath(); ctx.moveTo(ML, MT + ph + .5); ctx.lineTo(w - MR, MT + ph + .5); ctx.stroke();
  ctx.save(); ctx.beginPath(); ctx.rect(ML, MT - 4, pw, ph + 8); ctx.clip();
  return { ctx, w, h, pw, ph, X, Y, finish() {
    ctx.restore();
    const fx = X(sec(FRAMES[S.cur].t)); if (fx >= ML && fx <= w - MR) { ctx.strokeStyle = css('--cursor'); ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(fx, MT - 4); ctx.lineTo(fx, MT + ph); ctx.stroke(); }
    if (S.hoverT != null) { const hx = X(S.hoverT); ctx.strokeStyle = css('--text-secondary'); ctx.lineWidth = 1; ctx.setLineDash([3, 3]); ctx.beginPath(); ctx.moveTo(hx, MT - 4); ctx.lineTo(hx, MT + ph); ctx.stroke(); ctx.setLineDash([]); }
    if (def.brush) { const a = X(def.brush[0]), b = X(def.brush[1]); ctx.fillStyle = css('--text-secondary'); ctx.globalAlpha = .15; ctx.fillRect(Math.min(a, b), MT, Math.abs(b - a), ph); ctx.globalAlpha = 1; }
  } };
}
function dot(ctx, x, y, col, hollow, r = 4) {
  ctx.beginPath(); ctx.arc(x, y, r, 0, 7);
  if (hollow) { ctx.strokeStyle = col; ctx.lineWidth = 1.5; ctx.stroke(); }
  else { ctx.fillStyle = col; ctx.fill(); ctx.strokeStyle = css('--surface-1'); ctx.lineWidth = 1; ctx.stroke(); }
}
function nearestPoint(def, pts, ev) {
  const r = def.cv.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top; let best = null, bd = 144;
  for (const p of pts) { if (S.hidden.has(p.id)) continue; const dx = def._X(p.t) - mx, dy = def._Y(p.v) - my, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = p; } }
  return best;
}
function trackLegend(def) {
  def.legendEl.innerHTML = TRACK_IDS.map(id => `<span data-id="${id}" class="${S.hidden.has(id) ? 'off' : ''}">${sw(id)}T${id}</span>`).join('') + `<span style="cursor:default">${sw(TRACK_IDS[0], true)}stale repeat</span>`;
  def.legendEl.querySelectorAll('span[data-id]').forEach(el => el.onclick = () => { const id = +el.dataset.id; S.hidden.has(id) ? S.hidden.delete(id) : S.hidden.add(id); render(); });
}
function visible(pts) { return pts.filter(p => p.t >= S.view[0] - 1 && p.t <= S.view[1] + 1 && !S.hidden.has(p.id)); }
function lineSeries(F, key, col, scale = 1) {
  const { ctx, X, Y } = F; ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.lineJoin = 'round'; ctx.beginPath(); let started = false;
  for (let i = 0; i < INS.t.length; i++) { const t = sec(INS.t[i]); if (t < S.view[0] - 1 || t > S.view[1] + 1) continue;
    const x = X(t), y = Y(INS[key][i] * scale); started ? ctx.lineTo(x, y) : (ctx.moveTo(x, y), started = true); }
  ctx.stroke();
}
function insDomain(keys, pad, minSpan) {
  let lo = Infinity, hi = -Infinity;
  for (const key of keys) for (let i = 0; i < INS.t.length; i++) { const t = sec(INS.t[i]); if (t < S.view[0] || t > S.view[1]) continue; lo = Math.min(lo, INS[key][i]); hi = Math.max(hi, INS[key][i]); }
  if (!isFinite(lo)) return [0, 1]; const span = Math.max(hi - lo, minSpan); const m = (lo + hi) / 2; return [m - span / 2 - pad * span, m + span / 2 + pad * span];
}
function insHover(keys, labels, units) {
  return () => { if (S.hoverT == null) return null; const tms = S.hoverT * 1000 + T0;
    return `<b>${S.hoverT.toFixed(2)} s</b><br>` + keys.map((k, j) => `${labels[j]}: ${interp(k, tms).toFixed(2)} ${units[j]}`).join('<br>'); };
}

// radar range chart
let RANGE_PTS = radarPoints(d => d.r), RCS_PTS = radarPoints(d => d.rcs);
const rangeChart = {
  title: 'Radar range', unit: 'm · shift-click a point to pin its still-object curve', height: 230, legend: true,
  log: () => S.logRange,
  extra() { const s = document.createElement('span'); s.className = 'toggles'; s.style.margin = 0;
    s.innerHTML = '<label><input type="checkbox" id="logR"> log scale</label><label><input type="checkbox" id="guides" checked> still-object curves from the current report</label><button id="clearPins">clear pins</button>';
    setTimeout(() => { $('logR').onchange = e => { S.logRange = e.target.checked; render(); }; $('guides').onchange = e => { S.guides = e.target.checked; render(); }; $('clearPins').onclick = () => { S.pins = []; render(); }; });
    return s; },
  yDomain: () => { const v = visible(RANGE_PTS).map(p => p.v); const hi = v.length ? Math.max(...v) : 1200; return S.logRange ? [1, Math.max(10, hi * 1.1)] : [0, Math.max(10, hi * 1.05)]; },
  draw(F) {
    const { ctx, X, Y } = F;
    const curve = (t0ms, r0, col) => { // range a still object would have, given range r0 measured at t0ms
      const o0 = odoAt(t0ms); ctx.strokeStyle = col; ctx.lineWidth = 1.5; ctx.setLineDash([5, 4]); ctx.beginPath(); let st = false;
      for (let i = 0; i < INS.t.length; i += 2) { const t = sec(INS.t[i]); if (t < S.view[0] - 1 || t > S.view[1] + 1) continue;
        const r = r0 - (INS.odo[i] - o0); if (r <= 0.5) break; const x = X(t), y = Y(r); st ? ctx.lineTo(x, y) : (ctx.moveTo(x, y), st = true); }
      ctx.stroke(); ctx.setLineDash([]); };
    if (S.guides) { const k = radarInEffect(frameEff(FRAMES[S.cur])); if (k >= 0) for (const d of RADAR[k].d) if (!S.hidden.has(d.id)) curve(d.tu + S.cal.radarOff, d.r, trackColor(d.id)); }
    for (const p of S.pins) curve(p.tms, p.r, trackColor(p.id));
    for (const p of visible(RANGE_PTS)) dot(ctx, X(p.t), Y(p.v), trackColor(p.id), p.stale);
    // direct labels at each track's last visible point
    ctx.font = '11px system-ui'; ctx.fillStyle = css('--text-primary'); ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    for (const id of TRACK_IDS) { const pts = visible(RANGE_PTS).filter(p => p.id === id); if (pts.length) { const p = pts[pts.length - 1]; ctx.fillText('T' + id, X(p.t) + 7, Y(p.v) - 8); } }
  },
  hover(ev) { const p = nearestPoint(this, RANGE_PTS, ev); if (!p) return null; const d = p.d;
    return `${sw(p.id, p.stale)}<b>T${p.id}</b> at ${p.t.toFixed(2)} s<br>range ${d.r.toFixed(2)} m · RCS ${d.rcs.toFixed(1)} dBsm<br>count ${d.n} · age ${d.age.toFixed(2)} s${p.stale ? '<br>stale: measured ' + ((p.rep.t - d.tu) / 1000).toFixed(2) + ' s earlier' : ''}`; },
  pin(ev) { const p = nearestPoint(this, RANGE_PTS, ev); if (p) S.pins.push({ id: p.id, tms: p.d.tu + S.cal.radarOff, r: p.d.r }); },
};
const rcsChart = {
  title: 'Radar cross-section', unit: 'dBsm', height: 150, legend: true,
  yDomain: () => { const v = visible(RCS_PTS).map(p => p.v); return v.length ? [Math.min(...v) - 3, Math.max(...v) + 3] : [-30, 40]; },
  draw(F) { for (const p of visible(RCS_PTS)) dot(F.ctx, F.X(p.t), F.Y(p.v), trackColor(p.id), p.stale, 3.5); },
  hover(ev) { const p = nearestPoint(this, RCS_PTS, ev); return p ? `${sw(p.id, p.stale)}<b>T${p.id}</b> at ${p.t.toFixed(2)} s<br>RCS ${p.v.toFixed(1)} dBsm · range ${p.d.r.toFixed(1)} m` : null; },
};
const speedChart = { title: 'Speed', unit: 'm/s', height: 110, yDomain: () => { const d = insDomain(['spd'], .08, 1); return [Math.min(0, d[0]), d[1]]; },
  draw(F) { lineSeries(F, 'spd', css('--s1')); }, hover: insHover(['spd', 'odo'], ['speed', 'travelled'], ['m/s', 'm']) };
const hdgChart = { title: 'Heading', unit: '° clockwise from north', height: 100, yDomain: () => insDomain(['hdg'], .08, 1),
  draw(F) { lineSeries(F, 'hdg', css('--s1')); }, hover: insHover(['hdg', 'shdg'], ['heading', 'σ heading'], ['°', '°']) };
const attChart = { title: 'Pitch and roll', unit: '°', height: 110, staticLegend: [['pitch', '--s1'], ['roll', '--s2']], yDomain: () => insDomain(['pitch', 'roll'], .08, .5),
  draw(F) { lineSeries(F, 'pitch', css('--s1')); lineSeries(F, 'roll', css('--s2')); }, hover: insHover(['pitch', 'roll'], ['pitch', 'roll'], ['°', '°']) };
const FRAME_DT = FRAMES.slice(1).map((f, i) => ({ t: sec(f.t), v: f.t - FRAMES[i].t, id: -1, kind: 'frame' }));
const RADAR_DT = RADAR.slice(1).map((r, i) => ({ t: sec(r.t), v: r.t - RADAR[i].t, id: -2, kind: 'radar' }));
const timingChart = { title: 'Message intervals', unit: 'ms between consecutive messages', height: 110, staticLegend: [['frames', '--s1'], ['radar reports', '--s2']],
  yDomain: () => { const v = [...FRAME_DT, ...RADAR_DT].filter(p => p.t >= S.view[0] && p.t <= S.view[1]).map(p => p.v); return v.length ? [0, Math.max(...v) * 1.1] : [0, 1000]; },
  draw(F) { for (const p of FRAME_DT) if (p.t >= S.view[0] - 1 && p.t <= S.view[1] + 1) dot(F.ctx, F.X(p.t), F.Y(p.v), css('--s1'), false, 2.5);
    for (const p of RADAR_DT) if (p.t >= S.view[0] - 1 && p.t <= S.view[1] + 1) dot(F.ctx, F.X(p.t), F.Y(p.v), css('--s2'), false, 3); },
  hover(ev) { const p = nearestPoint(this, [...FRAME_DT, ...RADAR_DT], ev); return p ? `${p.kind} at ${p.t.toFixed(2)} s<br>${p.v} ms since previous` : null; } };
for (const c of [rangeChart, rcsChart, speedChart, hdgChart, attChart, timingChart]) makeChart(c);
for (const c of CHARTS) if (c.staticLegend) { const lg = document.createElement('div'); lg.className = 'legend';
  lg.innerHTML = c.staticLegend.map(([l, v]) => `<span style="cursor:default"><span class="sw" style="background:var(${v})"></span>${l}</span>`).join(''); c.cv.previousSibling.append(lg); }
function drawCharts() {
  for (const c of CHARTS) { const F = chartFrame(c); c._X = F.X; c._Y = F.Y; c.draw(F); F.finish(); if (c.legend) trackLegend(c); }
}

// ---------- transport ----------
const scrub = $('scrub'); scrub.max = FRAMES.length - 1;
function seek(i) { S.cur = Math.max(0, Math.min(FRAMES.length - 1, i)); scrub.value = S.cur; render(); }
scrub.addEventListener('input', () => seek(+scrub.value));
$('prev').onclick = () => seek(S.cur - 1); $('next').onclick = () => seek(S.cur + 1);
$('rate').onchange = e => { S.rate = +e.target.value; };
let playClock = null;
function togglePlay() { S.playing = !S.playing; $('play').textContent = S.playing ? 'Pause' : 'Play'; $('play').classList.toggle('on', S.playing);
  if (S.playing) { if (S.cur >= FRAMES.length - 1) seek(0); playClock = { wall: performance.now(), ride: FRAMES[S.cur].t }; requestAnimationFrame(tick); } }
function tick(now) { if (!S.playing) return;
  const rideT = playClock.ride + (now - playClock.wall) * S.rate; let i = S.cur;
  while (i < FRAMES.length - 1 && FRAMES[i + 1].t <= rideT) i++;
  if (i !== S.cur) seek(i); if (i >= FRAMES.length - 1) { togglePlay(); return; } requestAnimationFrame(tick); }
$('play').onclick = togglePlay;
$('rate').addEventListener('change', () => { if (S.playing) playClock = { wall: performance.now(), ride: FRAMES[S.cur].t }; });
addEventListener('keydown', ev => {
  if (ev.target.tagName === 'INPUT' && ev.target.type !== 'range' && ev.target.type !== 'checkbox') return;
  const n = ev.shiftKey ? 10 : 1;
  if (ev.key === 'ArrowRight') { seek(S.cur + n); ev.preventDefault(); } else if (ev.key === 'ArrowLeft') { seek(S.cur - n); ev.preventDefault(); }
  else if (ev.key === ' ') { togglePlay(); ev.preventDefault(); } else if (ev.key === 'Home') seek(0); else if (ev.key === 'End') seek(FRAMES.length - 1);
});
$('theme').onclick = () => { const r = document.documentElement, dark = getComputedStyle(document.body).colorScheme === 'dark'; r.dataset.theme = dark ? 'light' : 'dark'; render(); };
addEventListener('resize', () => { mapView.init = false; render(); });

function drawAll() {
  const fr = FRAMES[S.cur];
  $('clock').innerHTML = `<b>${sec(fr.t).toFixed(2)} s</b> · ${fmtUTC(fr.t)} UTC · frame ${fr.i}`;
  drawCam(); drawMap(); drawSide(); drawCharts();
}
seek(0);
