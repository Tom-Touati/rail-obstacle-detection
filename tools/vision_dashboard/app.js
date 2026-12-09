/* Vision-model comparison explorer. Static, no network beyond the local server. Data: runs/vision_dash/ (build_dashboard.py). */
'use strict';
const DATA = '../../runs/vision_dash/';
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fx = (x, d = 2) => (x == null || Number.isNaN(x) ? 'n/a' : Number(x).toFixed(d));

const COLORS = {
  'rtdetr:dets': '#ff5252', 'rtdetr:dets_hi': '#ff9f1c', 'rtdetr18:dets': '#ffe14d', 'rtdetr18:dets_hi': '#b6f542',
  'owlv2:dets': '#3de0ff', 'gdino:dets': '#c39bff', 'm2f': '#ff40a0', 'oneformer': '#00c2ff',
  'vlm_smol': '#ffd0a0', 'vlm_qwen25': '#a0ffd0', 'vlm_qwen2': '#d0d0ff', 'depth': '#ffffff',
};
const FLAG_INFO = {
  base_miss_cand_hit: ['#8fe3a4', 'Baseline missed, candidate found', 'A GT person (non-truncated) is missed by the Mask2Former baseline (person pixels on < 50 % of the box rows) and hit by this candidate at its fitted person threshold (score.py box_match: IoU >= 0.3, or foot row within max(3 px, 0.25 h) and foot column inside the box). One flag per (person, candidate). Candidates: the 6 detector cues and OneFormer.'],
  base_hit_all_miss: ['#ffb3a7', 'Baseline found, all candidates missed', 'A GT person hit by the baseline is missed by every candidate that has an output for the image (truncated OWLv2 does not count as a miss).'],
  fd_corridor: ['#d9b8ff', 'False detection on the clear corridor', 'score.py false-detection row for this cue: detection (after NMS, >= 8 px tall) with its foot inside the corridor, not excused (no GT object/excuse box match, not within 30 m of a hazard range), score >= the cue\'s fitted threshold for its group (person / objq / any). All range bands are flagged; score.md pools RailGoerl24 + OSDaR23 per band.'],
  clear_probe_fire: ['#e7c6ff', 'Fires on a clear-track probe', 'The cue\'s best "any"-group score in a clear-corridor probe region (score.py probe rule: box centre column inside the probe, foot row within -0.35 h .. +0.25 h of the probe bottom) is >= its fitted "any" threshold. Includes ride_clear probes.'],
  vlm_yes_clear: ['#ffcf8a', 'VLM yes on a clear probe', 'P(yes) for question q1 ("object on or across the track inside the red box?") >= the VLM\'s fitted q1 threshold on a clear (or ride_clear) probe.'],
  vlm_no_hazard: ['#ffe08a', 'VLM no on a hazard probe', 'q1 P(yes) below the fitted q1 threshold on a hazard (or ride_hazard) probe.'],
  disagree: ['#f5f59a', 'Models disagree', 'On one probe, >= 2 voters say hazard and >= 2 say clear. Voters (one per model, default resolution only, so RT-DETR hi variants do not vote twice): RT-DETR-R50, RT-DETR-R18, OWLv2, GDINO, M2F, OneFormer (each "any" score >= fitted "any" threshold) and the 3 VLMs (q1 >= fitted q1 threshold). Depth has no fitted threshold and does not vote.'],
  gt_small: ['#bfe3ff', 'GT box < 14 px', 'A hazard-group GT object (person, vehicle, animal, object, train; truncated ones included) has h_px < 14 (score.py bin "<14").'],
  gt_border: ['#c9d7ff', 'GT box touches the border', 'A hazard-group GT box is within 1 px of an image edge (truncated ones included; score.py skips truncated boxes).'],
  trunc_missing: ['#d0d0d0', 'Output missing (stage truncated)', 'No OWLv2 output for the image (stage cut at 1292/1798 images), or no / partial SmolVLM answers for its probes (stage cut at 328/880 probes).'],
  pilot: ['#ffc2e0', 'Pilot-touched', 'pilot_seen (the image carried a CPU-pilot probe; score.py\'s primary report moves such test images to "test_pilot_seen") or pilot_scene (its scenario was touched by the pilot).'],
  fit: ['#e0e0e0', 'Fit split', 'Image in the threshold-fitting split, not the held-out test split.'],
  ride: ['#ffd9b3', 'Ride (in-sample)', 'Frame from our own ride: hindsight labels, in-sample, never used to choose.'],
  label_problem: ['#ff9e9e', 'Possible label problem', 'A GT object with zero/negative size, a box outside the image (> 1 px), h_px differing from the box height by > 1 px, or two objects with IoU >= 0.9.'],
};
const FLAG_SHORT = { base_miss_cand_hit: 'B✗C✓', base_hit_all_miss: 'B✓all✗', fd_corridor: 'FD', clear_probe_fire: 'clear fire', vlm_yes_clear: 'yes@clear', vlm_no_hazard: 'no@hazard', disagree: 'disagree', gt_small: '<14px', gt_border: 'border', trunc_missing: 'cut', pilot: 'pilot', fit: 'fit', ride: 'ride', label_problem: 'label?' };
const OUTCOMES = {
  any: 'any', miss: 'GT person missed (k < n)', hit: 'all GT persons hit', fd: 'false detection / clear-probe fire',
  missing: 'missing output', vyc: 'VLM yes on clear', vnh: 'VLM no on hazard', vok: 'VLM all correct',
};
const DS_SHORT = { railgoerl24: 'RG24', osdar23: 'OSDaR', ride: 'ride', synthetic: 'synth' };
const SPLIT_SHORT = { fit: 'fit', test: 'test', test_pilot_seen: 'test-pilot', insample: 'in-sample', robust: 'robust' };
const SPLITS = { fit: 'fit', test: 'test', test_pilot_seen: 'test (pilot-seen, excluded)', insample: 'ride in-sample', robust: 'synthetic (robust)' };

let D = null;                 // data.json
let view = [];                // filtered + sorted sample indices
let selIdx = 0;               // position in view
let sortKey = 'id', sortDir = 1;
let cur = null;               // per-sample raw json of the open scene
const layerOn = { gt: true, gttr: true, excuse: false, struct: false, corridor: true, probes: true, fd: true, m2f: false, oneformer: false, depth: false };
let thrMode = 'fitted', rawThr = 0.3, depthOpacity = 0.6;
let Z = { s: 1, tx: 0, ty: 0 };

// ------------------------------------------------------------------ boot
async function boot() {
  const theme = localStorage.getItem('vd-theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  setTheme(theme);
  $('#status').textContent = 'loading data ...';
  try {
    const r = await fetch(DATA + 'data.json', { cache: 'no-cache' });
    if (!r.ok) throw new Error(r.status + ' ' + r.statusText);
    D = await r.json();
  } catch (e) {
    $('#status').textContent = '';
    $('#table-wrap').innerHTML = `<p class="warn">Could not load ${esc(DATA)}data.json (${esc(e.message)}). Run <code>python tools/vision_dashboard/build_dashboard.py</code> and serve the repo root with <code>python -m http.server 8766</code>.</p>`;
    return;
  }
  D.samples.forEach((s, i) => { s._i = i; s._ftypes = new Set(s.flags.map((f) => f.t)); });
  D.byId = Object.fromEntries(D.samples.map((s) => [s.id, s]));
  for (const c of D.cues) if (!(c in layerOn)) layerOn['det:' + c] = false;
  layerOn['det:rtdetr:dets'] = true;
  $('#status').textContent = `${D.samples.length} samples, built ${D.built}`;
  initFilters();
  initFlagsHelp();
  initEvents();
  applyFilters();
  route();
}

function setTheme(t) {
  document.documentElement.setAttribute('data-theme', t);
  localStorage.setItem('vd-theme', t);
  $('#btn-theme').textContent = t === 'dark' ? 'Light mode' : 'Dark mode';
}

// ------------------------------------------------------------------ filters
function opts(sel, items, keep) {
  const el = $(sel), old = keep ? el.value : '';
  el.innerHTML = items.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join('');
  if (keep && items.some(([v]) => v === old)) el.value = old;
}
function initFilters() {
  const cnt = (f) => { const m = {}; D.samples.forEach((s) => { const k = f(s); m[k] = (m[k] || 0) + 1; }); return m; };
  const ds = cnt((s) => s.ds);
  opts('#f-ds', [['', 'all'], ...Object.keys(ds).sort().map((k) => [k, `${k} (${ds[k]})`])]);
  const sp = cnt((s) => s.split);
  opts('#f-split', [['', 'all'], ...Object.keys(sp).map((k) => [k, `${SPLITS[k] || k} (${sp[k]})`])]);
  opts('#f-bin', [['', 'all'], ...D.bins.map((b) => [b, `person ${b} px`]), ['obj', 'has non-person object'], ['none', 'no GT person']]);
  const fc = {}; D.samples.forEach((s) => s._ftypes.forEach((t) => { fc[t] = (fc[t] || 0) + 1; }));
  opts('#f-flag', [['', 'all'], ['__any', 'any flag'], ...Object.keys(FLAG_INFO).map((k) => [k, `${FLAG_INFO[k][1]} (${fc[k] || 0})`])]);
  opts('#f-model', [['', 'any model'], ...D.cues.map((c) => [c, `${D.short[c]} (${c})`]), ...D.vlms.map((v) => [v, `${D.short[v]} (${v})`])]);
  opts('#f-outcome', Object.entries(OUTCOMES));
  updateScenarios();
}
function updateScenarios() {
  const ds = $('#f-ds').value, m = {};
  D.samples.forEach((s) => { if (!ds || s.ds === ds) m[s.sc] = (m[s.sc] || 0) + 1; });
  opts('#f-sc', [['', 'all'], ...Object.keys(m).sort().map((k) => [k, `${k} (${m[k]})`])], true);
}
function outcomeMatch(s, m, oc) {
  if (oc === 'any') return true;
  const models = m ? [m] : [...D.cues, ...D.vlms];
  return models.some((c) => {
    const o = s.out[c];
    if (!o) return false;
    if (oc === 'missing') return o.st === 'missing';
    if (o.st !== 'ok') return false;
    if (oc === 'miss') return o.n != null && o.k < o.n;
    if (oc === 'hit') return o.n != null && o.k === o.n;
    if (oc === 'fd') return (o.fd || 0) + (o.clr_fire || 0) > 0;
    if (oc === 'vyc') return (o.cl_yes || 0) > 0;
    if (oc === 'vnh') return o.hz != null && o.hz_yes < o.hz;
    if (oc === 'vok') return o.hz != null && o.hz_yes === o.hz && !o.cl_yes;
    return false;
  });
}
function applyFilters(keepSel = true) {
  const q = $('#f-search').value.trim().toLowerCase(), ds = $('#f-ds').value, sc = $('#f-sc').value, sp = $('#f-split').value;
  const bin = $('#f-bin').value, fl = $('#f-flag').value, m = $('#f-model').value, oc = $('#f-outcome').value;
  const curId = view.length ? D.samples[view[selIdx]]?.id : null;
  view = D.samples.filter((s) => {
    if (q && !s.id.toLowerCase().includes(q)) return false;
    if (ds && s.ds !== ds) return false;
    if (sc && s.sc !== sc) return false;
    if (sp && s.split !== sp) return false;
    if (bin === 'obj' && !s.no) return false;
    if (bin === 'none' && s.np) return false;
    if (bin && !['obj', 'none'].includes(bin) && !s.gtr.some((g) => g.g === 'person' && g.b === bin)) return false;
    if (fl === '__any' && !s.flags.length) return false;
    if (fl && fl !== '__any') {
      if (!s._ftypes.has(fl)) return false;
      if (m && !s.flags.some((f) => f.t === fl && (f.m === m || f.m == null))) return false;
    }
    if (!outcomeMatch(s, m, oc)) return false;
    return true;
  }).map((s) => s._i);
  sortView();
  selIdx = 0;
  if (keepSel && curId) { const k = view.findIndex((i) => D.samples[i].id === curId); if (k >= 0) selIdx = k; }
  $('#count').textContent = `${view.length} / ${D.samples.length} samples`;
  renderTable();
}
function sortVal(s, key) {
  if (key === 'gt') return s.np * 1000 + s.no;
  if (key === 'h') return s.hmin == null ? 1e9 : s.hmin;
  if (key === 'flags') return s.flags.length;
  if (key.startsWith('out:')) {
    const o = s.out[key.slice(4)];
    if (!o || o.st !== 'ok') return -1;
    if (o.n != null) return o.k / o.n - (o.fd ? 0.001 * o.fd : 0);
    if (o.hz != null) return (o.hz ? o.hz_yes / o.hz : 1) - (o.cl_yes || 0);
    return 1 - 0.001 * (o.fd || 0);
  }
  return s[key];
}
function sortView() {
  view.sort((a, b) => {
    const x = sortVal(D.samples[a], sortKey), y = sortVal(D.samples[b], sortKey);
    if (x === y) return D.samples[a].id < D.samples[b].id ? -1 : 1;
    if (x == null) return 1; if (y == null) return -1;
    return (x < y ? -1 : 1) * sortDir;
  });
}

// ------------------------------------------------------------------ table / grid
function ocCell(c, o) {
  if (!o) return '<span class="oc none">&middot;</span>';
  if (o.st === 'missing') return `<span class="oc missing" title="no output${o.trunc ? ' (stage truncated)' : ''}">${o.trunc ? 'cut' : 'n/a'}</span>`;
  if (o.st === 'none') return '<span class="oc none" title="no probes on this image">&middot;</span>';
  if (o.hz != null) {          // VLM
    const bad = (o.hz_yes < o.hz) || o.cl_yes > 0;
    const t = `hazard probes yes ${o.hz_yes}/${o.hz}; clear probes yes ${o.cl_yes}/${o.cl}; structure yes ${o.sp_yes}/${o.sp}${o.part ? '; partial (truncated)' : ''}`;
    const txt = (o.hz ? `H${o.hz_yes}/${o.hz}` : '') + (o.cl ? ` C${o.cl_yes}/${o.cl}` : '') + (!o.hz && !o.cl ? `S${o.sp_yes}/${o.sp}` : '');
    return `<span class="oc ${bad ? 'miss' : 'hit'}" title="${esc(t)}">${esc(txt.trim())}</span>`;
  }
  const fd = (o.fd || 0) + (o.clr_fire || 0);
  let cls = 'none', txt = '&middot;';
  if (o.n != null) { cls = o.k === o.n ? 'hit' : (o.k === 0 ? 'miss' : 'part'); txt = `${o.k}/${o.n}`; }
  else if (fd) { cls = 'fd'; txt = ''; }
  if (fd) txt += `${txt ? ' ' : ''}FD${fd}`;
  const t = `${o.n != null ? `GT persons hit ${o.k}/${o.n}; ` : ''}corridor false detections ${o.fd || 0}; clear-probe fires ${o.clr_fire || 0}`;
  return `<span class="oc ${cls}" title="${esc(t)}">${txt}</span>`;
}
function chips(s, max = 99) {
  const seen = new Map();
  s.flags.forEach((f) => { const k = f.t + (f.m ? '|' + f.m : ''); if (!seen.has(k)) seen.set(k, f); });
  const arr = [...seen.values()];
  return arr.slice(0, max).map((f) => {
    const [col, name] = FLAG_INFO[f.t] || ['#ddd', f.t];
    const lab = (FLAG_SHORT[f.t] || f.t) + (f.m ? ` ${D.short[f.m] || f.m}` : '');
    return `<span class="chip" style="background:${col}" title="${esc(name + (f.m ? ' (' + f.m + ')' : '') + ': ' + f.why)}">${esc(lab)}</span>`;
  }).join('') + (arr.length > max ? `<span class="muted"> +${arr.length - max}</span>` : '');
}
function gtSummary(s) {
  if (s.ds === 'synthetic') return '<span class="muted">no GT</span>';
  const h = s.np ? ` <span class="muted">${fx(s.hmin, 0)}-${fx(s.hmax, 0)}px</span>` : '';
  const t = `${s.np} persons (${s.np ? fx(s.hmin, 0) + '-' + fx(s.hmax, 0) + ' px' : '-'}), ${s.no} non-person hazards, ${s.ntr} truncated, ${s.npr} probes`;
  return `<span title="${esc(t)}">P${s.np} O${s.no}${s.ntr ? `<span class="muted">+${s.ntr}t</span>` : ''}${h}${s.npr ? ` <span class="muted">${s.npr}pr</span>` : ''}</span>`;
}
function renderTable() {
  const wrap = $('#table-wrap');
  const models = [...D.cues, ...D.vlms];
  if ($('#f-grid').checked) {
    wrap.innerHTML = `<div class="grid">${view.map((i, k) => {
      const s = D.samples[i];
      return `<div class="card${k === selIdx ? ' sel' : ''}" data-k="${k}" role="button" tabindex="-1" aria-label="${esc(s.id)}">
        <img loading="lazy" src="${DATA}thumb/${esc(s.id)}.jpg" alt="">
        <div class="cap"><b class="mono">${esc(s.id)}</b><br>${esc(s.ds)} · ${esc(s.sc)} · ${esc(SPLITS[s.split] || s.split)}<br>${gtSummary(s)}<br>${chips(s, 4)}</div></div>`;
    }).join('')}</div>`;
  } else {
    const head = [['', ''], ['id', 'id'], ['ds', 'data'], ['sc', 'scenario'], ['split', 'split'], ['gt', 'GT'], ['flags', 'flags'],
      ...models.map((c) => ['out:' + c, D.short[c]])];
    const th = head.map(([k, t]) => `<th ${k ? `data-k="${esc(k)}"` : ''} ${k === sortKey ? `aria-sort="${sortDir > 0 ? 'ascending' : 'descending'}"` : ''} title="${esc(k.startsWith('out:') ? k.slice(4) + ' outcome' : t)}">${esc(t)}</th>`).join('');
    const rows = view.map((i, k) => {
      const s = D.samples[i];
      return `<tr data-k="${k}" class="${k === selIdx ? 'sel' : ''}">
        <td class="thumb"><img loading="lazy" src="${DATA}thumb/${esc(s.id)}.jpg" alt=""></td>
        <td class="id ell" title="${esc(s.id)}">${esc(s.id)}</td><td>${esc(DS_SHORT[s.ds] || s.ds)}</td><td class="ell" title="${esc(s.sc)}">${esc(s.sc)}</td><td title="${esc((SPLITS[s.split] || s.split) + (s.ps ? '; pilot-seen' : s.pscn ? '; pilot scene' : ''))}">${esc(SPLIT_SHORT[s.split] || s.split)}${s.ps || s.pscn ? '<sup title="pilot-touched">P</sup>' : ''}</td>
<td>${gtSummary(s)}</td>
        <td class="flags">${chips(s, 3)}</td>
        ${models.map((c) => `<td>${ocCell(c, s.out[c])}</td>`).join('')}</tr>`;
    }).join('');
    wrap.innerHTML = `<table class="samples"><thead><tr>${th}</tr></thead><tbody>${rows}</tbody></table>`;
  }
  scrollSel();
}
function scrollSel() {
  const el = $('#table-wrap').querySelector(`[data-k="${selIdx}"]:not(th)`);
  if (el) el.scrollIntoView({ block: 'nearest' });
}
function setSel(k) {
  if (!view.length) return;
  selIdx = Math.max(0, Math.min(view.length - 1, k));
  $('#table-wrap').querySelectorAll('.sel').forEach((e) => e.classList.remove('sel'));
  const el = $('#table-wrap').querySelector(`[data-k="${selIdx}"]:not(th)`);
  if (el) { el.classList.add('sel'); el.scrollIntoView({ block: 'nearest' }); }
}

// ------------------------------------------------------------------ routing
function route() {
  const h = location.hash || '#/table';
  const [, v, id] = h.split('/');
  ['table', 'scene', 'summary'].forEach((n) => { $('#view-' + n).hidden = n !== v; $('#nav-' + n).classList.toggle('active', n === v); });
  if (v === 'scene') {
    let sid = id ? decodeURIComponent(id) : (view.length ? D.samples[view[selIdx]].id : D.samples[0].id);
    const k = view.findIndex((i) => D.samples[i].id === sid);
    if (k >= 0) selIdx = k;
    openScene(sid);
  } else if (v === 'summary') renderSummary();
  else if (v !== 'table') { location.hash = '#/table'; }
  else scrollSel();
}
function go(k) {
  setSel(k);
  if (!$('#view-scene').hidden && view.length) location.hash = '#/scene/' + encodeURIComponent(D.samples[view[selIdx]].id);
}

// ------------------------------------------------------------------ scene
async function openScene(id) {
  const s = D.byId[id];
  if (!s) { $('#s-title').textContent = 'unknown id ' + id; return; }
  $('#s-title').textContent = id;
  const k = view.findIndex((i) => D.samples[i].id === id);
  $('#s-pos').textContent = k >= 0 ? `${k + 1} / ${view.length} in filtered list` : '(not in the filtered list)';
  try {
    const r = await fetch(DATA + 'samples/' + encodeURIComponent(id) + '.json', { cache: 'no-cache' });
    cur = await r.json();
  } catch (e) { $('#s-panel').textContent = 'could not load sample json: ' + e.message; return; }
  if (cur.id !== id) return;
  $('#s-img').src = DATA + 'img/' + id + '.jpg';
  $('#s-ovl-m2f').src = cur.seg.m2f ? DATA + cur.seg.m2f.png : '';
  $('#s-ovl-oneformer').src = cur.seg.oneformer ? DATA + cur.seg.oneformer.png : '';
  $('#s-depth').src = cur.depth && cur.depth.jpg ? DATA + cur.depth.jpg : '';
  if (!Z.init) fit();
  renderLayers();
  drawScene();
  renderPanel(s, cur);
}
function thrFor(cue, label) {
  if (thrMode === 'raw') return rawThr;
  const grp = (label === 'person' || label === 'child') ? 'person' : 'objq';
  const t = D.thr[cue + '|' + grp];
  return t == null ? Infinity : t;
}
function renderLayers() {
  const L = [];
  const cb = (key, label, color, extra = '') => `<label><input type="checkbox" data-layer="${esc(key)}" ${layerOn[key] ? 'checked' : ''}>${color ? `<span class="sw" style="background:${color}"></span>` : ''}${label}${extra}</label>`;
  L.push(cb('gt', 'GT boxes', '#ffffff'), cb('gttr', 'truncated GT (dashed)', '#bbbbbb'), cb('excuse', 'excuse boxes', '#999999'), cb('struct', 'structures', '#7fa7ff'),
    cb('corridor', 'corridor', '#66ff99'), cb('probes', 'probes + VLM P(yes)', '#ffb000'), cb('fd', 'false detections (thick)', '#ff00ff'));
  D.cues.filter((c) => c !== 'm2f' && c !== 'oneformer').forEach((c, i) => {
    const t = thrMode === 'raw' ? `>= ${rawThr}` : `p>=${fx(D.thr[c + '|person'])}, obj>=${fx(D.thr[c + '|objq'])}`;
    L.push(cb('det:' + c, `${i + 1} ${D.short[c]}`, COLORS[c], ` <span class="muted">(${t}${cur && !cur.dets[c] ? ', no output' : ''})</span>`));
  });
  L.push(cb('m2f', '7 M2F outlines', COLORS.m2f, cur && !cur.seg.m2f ? ' <span class="muted">(none)</span>' : ''));
  L.push(cb('oneformer', '8 OneFormer outlines', COLORS.oneformer, cur && !cur.seg.oneformer ? ' <span class="muted">(none)</span>' : ''));
  L.push(cb('depth', 'depth (disparity, turbo)', 'linear-gradient(90deg,#30123b,#28bceb,#a4fc3c,#fb8022,#7a0403)'));
  L.push(`<label>depth opacity <input type="range" id="depth-op" min="0" max="1" step="0.05" value="${depthOpacity}"></label>`);
  L.push(`<label>boxes <select id="thr-mode"><option value="fitted">above fitted threshold</option><option value="raw">above custom score</option></select></label>`);
  L.push(`<label>custom <input type="range" id="raw-thr" min="0.05" max="0.95" step="0.05" value="${rawThr}"> <span id="raw-thr-v">${rawThr}</span></label>`);
  L.push('<span class="muted">Segmentation outline colours: <span class="sw" style="background:rgb(255,64,160)"></span> person <span class="sw" style="background:rgb(0,200,255)"></span> other thing <span class="sw" style="background:rgb(255,200,0)"></span> rail (Vistas Rail Track / COCO railroad); turn on one segmenter at a time.</span>');
  $('#layers').innerHTML = L.join('');
  $('#thr-mode').value = thrMode;
}
function svgLabel(x, y, text, color, s) {
  const fs = 12 / s, pad = 2 / s, w = text.length * fs * 0.58 + 2 * pad, h = fs + 2 * pad;
  const yy = Math.max(0, y - h);
  return `<g><rect x="${x}" y="${yy}" width="${w}" height="${h}" fill="rgba(0,0,0,0.78)" stroke="${color}" stroke-width="${1 / s}"/>` +
    `<text x="${x + pad}" y="${yy + h - pad - fs * 0.18}" font-size="${fs}" fill="#fff">${esc(text)}</text></g>`;
}
function rect(b, color, s, opts = {}) {
  const w = (opts.w || 2) / s;
  const dash = opts.dash ? `stroke-dasharray="${6 / s},${4 / s}"` : '';
  return `<rect x="${b[0]}" y="${b[1]}" width="${Math.max(0.5, b[2] - b[0])}" height="${Math.max(0.5, b[3] - b[1])}" fill="none" stroke="#000" stroke-opacity="0.7" stroke-width="${w + 2 / s}"/>` +
    `<rect x="${b[0]}" y="${b[1]}" width="${Math.max(0.5, b[2] - b[0])}" height="${Math.max(0.5, b[3] - b[1])}" fill="none" stroke="${color}" stroke-width="${w}" ${dash}/>`;
}
function drawScene() {
  if (!cur) return;
  const s = Z.s, out = [], labels = [];
  $('#s-ovl-m2f').style.display = layerOn.m2f && cur.seg.m2f ? '' : 'none';
  $('#s-ovl-oneformer').style.display = layerOn.oneformer && cur.seg.oneformer ? '' : 'none';
  $('#s-depth').style.display = layerOn.depth && cur.depth && cur.depth.jpg ? '' : 'none';
  $('#s-depth').style.opacity = depthOpacity;
  if (layerOn.corridor && cur.corridor.length) {
    const L = cur.corridor.map((c) => `${c[1] - c[2]},${c[0]}`), R = cur.corridor.map((c) => `${c[1] + c[2]},${c[0]}`).reverse();
    out.push(`<polygon points="${[...L, ...R].join(' ')}" fill="rgba(102,255,153,0.10)" stroke="#66ff99" stroke-width="${1.5 / s}" stroke-dasharray="${4 / s},${3 / s}"/>`);
    const marks = cur.corridor.filter((c, i) => i % 15 === 0);
    marks.forEach((c) => labels.push(svgLabel(c[1] + c[2] + 3 / s, c[0] + 6 / s, `${c[3].toFixed(0)} m`, '#66ff99', s)));
  }
  if (layerOn.excuse) cur.excuse.forEach((b) => out.push(rect(b, '#999999', s, { w: 1, dash: true })));
  if (layerOn.struct) (cur.structures || []).forEach((st) => { out.push(rect(st.box, '#7fa7ff', s, { w: 1.5 })); labels.push(svgLabel(st.box[0], st.box[1], st.cls, '#7fa7ff', s)); });
  // detections
  for (const c of D.cues) {
    if (!layerOn['det:' + c] || !cur.dets[c]) continue;
    for (const [lab, sc, b] of cur.dets[c]) {
      if (b[3] - b[1] < 8 || sc < thrFor(c, lab)) continue;
      out.push(rect(b, COLORS[c], s, { w: 1.5 }));
      labels.push(svgLabel(b[0], b[1], `${D.short[c]} ${lab} ${sc.toFixed(2)}`, COLORS[c], s));
    }
  }
  if (layerOn.fd) cur.fd.forEach((d) => { out.push(rect(d.box, '#ff00ff', s, { w: 4 })); labels.push(svgLabel(d.box[0], d.box[3] + 16 / s, `FD ${D.short[d.c]} ${d.g} ${d.s} ${d.band} m`, '#ff00ff', s)); });
  // GT
  if (layerOn.gt) cur.objects.forEach((o) => {
    if (o.truncated && !layerOn.gttr) return;
    out.push(rect(o.box, o.truncated ? '#bbbbbb' : '#ffffff', s, { w: 2, dash: o.truncated }));
    labels.push(svgLabel(o.box[0], o.box[3] + 16 / s, `GT ${o.cls} ${o.h_px != null ? o.h_px.toFixed(0) + 'px' : ''}${o.Z != null ? ' ' + o.Z.toFixed(0) + 'm' : ''}${o.truncated ? ' trunc' : ''}`, '#ffffff', s));
  });
  // probes
  if (layerOn.probes) cur.probes.forEach((p) => {
    const col = { hazard: '#ff7043', clear: '#66ff99', structure: '#7fa7ff', ride_hazard: '#ff7043', ride_clear: '#66ff99' }[p.kind] || '#ffb000';
    out.push(`<rect x="${p.crop[0]}" y="${p.crop[1]}" width="${p.crop[2] - p.crop[0]}" height="${p.crop[3] - p.crop[1]}" fill="none" stroke="${col}" stroke-opacity="0.5" stroke-width="${1 / s}" stroke-dasharray="${2 / s},${3 / s}"/>`);
    out.push(rect(p.box, col, s, { w: 2, dash: true }));
    const vl = D.vlms.filter((v) => cur.vlm[v] && cur.vlm[v][p.id]).map((v) => `${D.short[v]} ${cur.vlm[v][p.id].q1.p_yes.toFixed(2)} ${p.yes[v] ? 'yes' : 'no'}`);
    labels.push(svgLabel(p.box[2] + 2 / s, p.box[1] + 14 / s, `${p.kind}${p.group ? ' ' + p.group : ''}`, col, s));
    if (vl.length) labels.push(svgLabel(p.box[2] + 2 / s, p.box[1] + 30 / s, 'q1 ' + vl.join(' '), col, s));
  });
  $('#s-svg').innerHTML = out.join('') + labels.join('');
}

// zoom / pan
function applyZ() { $('#stage').style.transform = `translate(${Z.tx}px,${Z.ty}px) scale(${Z.s})`; }
function fit() { const vp = $('#viewport'); Z.s = vp.clientWidth / 1280; Z.tx = 0; Z.ty = 0; Z.init = true; Z.fit = Z.s; applyZ(); drawScene(); }
function zoomAt(f, cx, cy) {
  const vp = $('#viewport').getBoundingClientRect();
  if (cx == null) { cx = vp.width / 2; cy = vp.height / 2; }
  const ns = Math.max(Z.fit * 0.5, Math.min(Z.fit * 24, Z.s * f));
  Z.tx = cx - (cx - Z.tx) * ns / Z.s; Z.ty = cy - (cy - Z.ty) * ns / Z.s; Z.s = ns;
  applyZ(); drawScene();
}

// ------------------------------------------------------------------ side panel
function renderPanel(s, c) {
  const P = [];
  const m = c.meta;
  P.push(`<h3>Sample</h3><table><tr><th>id</th><td class="mono">${esc(c.id)}</td></tr><tr><th>dataset</th><td>${esc(m.dataset)}</td></tr><tr><th>scenario</th><td>${esc(m.scenario)}</td></tr>
    <tr><th>split</th><td>${esc(SPLITS[m.split] || m.split)} <span class="muted">(manifest: ${esc(m.manifest_split)})</span></td></tr><tr><th>pilot</th><td>seen ${m.pilot_seen ? 'yes' : 'no'}, scene ${m.pilot_scene ? 'yes' : 'no'}</td></tr>
    <tr><th>f_px</th><td>${fx(m.f_px, 1)}</td></tr><tr><th>source</th><td class="mono">${esc(m.src)}</td></tr><tr><th>baseline seg</th><td class="mono">${esc(m.seg || 'none')}</td></tr>
    ${c.ride_Z ? `<tr><th>ride ranges</th><td>${Object.entries(c.ride_Z).map(([k, v]) => `${esc(k)} ${fx(v, 0)} m`).join(', ')}</td></tr>` : ''}</table>`);
  P.push(`<h3>Flags (${s.flags.length})</h3>` + (s.flags.length ? `<table>${s.flags.map((f) => `<tr><td><span class="chip" style="background:${(FLAG_INFO[f.t] || ['#ddd'])[0]}">${esc((FLAG_INFO[f.t] || [0, f.t])[1])}</span></td><td>${esc(f.m ? D.short[f.m] || f.m : '')}</td><td>${esc(f.why)}</td></tr>`).join('')}</table>` : '<p class="muted">none</p>'));
  P.push('<h3>Outcomes</h3><table><tr><th>model</th><th>outcome</th><th>threshold(s)</th></tr>' +
    [...D.cues, ...D.vlms].map((k) => `<tr><td>${esc(D.short[k])} <span class="muted">${esc(k)}</span></td><td>${ocCell(k, s.out[k])}</td><td class="mono">${k.startsWith('vlm') ? `q1 ${fx(D.thr[k + '|q1'])}, q2 ${fx(D.thr[k + '|q2'])}` : `p ${fx(D.thr[k + '|person'])} / any ${fx(D.thr[k + '|any'])}${D.thr[k + '|objq'] != null ? ' / objq ' + fx(D.thr[k + '|objq']) : ''}`}</td></tr>`).join('') + '</table>');
  // GT
  const gs = Object.fromEntries(c.gt_scores.map((g) => [g.k, g.sc]));
  if (c.objects.length) {
    const cols = [...D.cues, 'depth'];
    P.push(`<h3>GT objects (${c.objects.length})</h3><p class="muted">Cell = best matched score per cue (person group for persons, any group otherwise; segmenters 1/0 = >= 50 % of rows; depth = standing fraction, no fitted threshold). Highlighted = below the fitted threshold.</p>
      <div style="overflow:auto"><table><tr><th>k</th><th>class</th><th>h px</th><th>Z m</th><th>lat m</th>${cols.map((x) => `<th title="${esc(x)}">${esc(D.short[x])}</th>`).join('')}</tr>` +
      c.objects.map((o) => {
        const sc = gs[o.k] || {};
        const grp = o.group === 'person' ? 'person' : 'any';
        return `<tr><td>${o.k}</td><td>${esc(o.cls)}${o.truncated ? ' <span class="muted">(trunc)</span>' : ''}</td><td>${fx(o.h_px, 1)}</td><td>${fx(o.Z, 1)}</td><td>${fx(o.lat, 1)}</td>` +
          cols.map((x) => {
            const v = sc[x];
            if (!v) return '<td class="muted">-</td>';
            const val = x === 'depth' ? v.any : v[grp];
            const t = D.thr[x + '|' + grp];
            const bad = x !== 'depth' && o.group !== 'structure' && t != null && val < t;
            return `<td class="${bad ? 'bad' : ''}">${fx(val)}</td>`;
          }).join('') + '</tr>';
      }).join('') + '</table></div>');
  }
  // probes
  if (c.probes.length) {
    P.push(`<h3>Probes (${c.probes.length})</h3>` + c.probes.map((p) => {
      const rows = Object.entries(p.sc).map(([k, v]) => `<tr><td>${esc(D.short[k] || k)}</td><td class="mono">${Object.entries(v).map(([a, b]) => `${a} ${fx(b)}`).join(', ')}</td><td>${p.yes[k] == null ? '' : (p.yes[k] ? 'hazard' : 'clear')}</td></tr>`).join('');
      const vl = D.vlms.map((v) => { const o = c.vlm[v] && c.vlm[v][p.id]; return o ? `<tr><td>${esc(D.short[v])}</td><td class="mono">q1 P(yes) ${fx(o.q1.p_yes, 3)} (mass ${fx(o.q1.mass, 3)}, top "${esc(o.q1.top)}", ${fx(o.q1.sec * 1000, 0)} ms); q2 ${fx(o.q2.p_yes, 3)} (top "${esc(o.q2.top)}")</td><td></td></tr>` : `<tr><td>${esc(D.short[v])}</td><td class="muted">no answer${D.metas[v] && D.metas[v].truncated ? ' (stage truncated)' : ''}</td><td></td></tr>`; }).join('');
      return `<details ${c.probes.length <= 3 ? 'open' : ''}><summary><b>${esc(p.kind)}</b> ${esc(p.group || '')} <span class="mono">${esc(p.id)}</span> ${p.h ? fx(p.h, 0) + ' px' : ''} ${p.Z != null ? fx(p.Z, 0) + ' m' : ''} <span class="muted">split ${esc(p.split)}</span></summary>
        <table><tr><th>cue</th><th>score (by group)</th><th>verdict</th></tr>${rows}${vl}</table></details>`;
    }).join(''));
  }
  if (c.fd.length) P.push(`<h3>False detections counted by score.py (${c.fd.length})</h3><table><tr><th>cue</th><th>group</th><th>score</th><th>band</th><th>box</th></tr>${c.fd.map((d) => `<tr><td>${esc(D.short[d.c])}</td><td>${esc(d.g)}</td><td>${fx(d.s)}</td><td>${esc(d.band)}</td><td class="mono">${d.box.map((x) => x.toFixed(0)).join(',')}</td></tr>`).join('')}</table>`);
  // segmentation + depth
  const sg = ['m2f', 'oneformer'].map((k) => c.seg[k] ? `<tr><td>${esc(D.short[k])}</td><td>${c.seg[k].person_blobs}</td><td>${c.seg[k].thing_blobs}</td><td>${c.seg[k].person_px}</td><td>${c.seg[k].rail_px}</td></tr>` : `<tr><td>${esc(D.short[k])}</td><td colspan="4" class="muted">no output</td></tr>`).join('');
  P.push(`<h3>Segmentation summary</h3><table><tr><th>model</th><th>person blobs >= 8 px</th><th>thing blobs</th><th>person px</th><th>rail px</th></tr>${sg}</table>`);
  if (c.depth) {
    const pl = c.depth.plane;
    const sf = c.objects.map((o) => gs[o.k] && gs[o.k].depth ? `${o.cls} k=${o.k}: ${fx(gs[o.k].depth.any)}` : null).filter(Boolean);
    const sp = c.probes.filter((p) => p.sc.depth).map((p) => `${p.kind} ${p.group || ''}: ${fx(p.sc.depth.any)}`);
    P.push(`<h3>Depth-anomaly summary (Depth Anything V2 Small)</h3><p>disparity range ${fx(c.depth.min, 2)}..${fx(c.depth.max, 2)}; ground plane d = a v + b on the baseline Rail Track pixels (Z <= 150 m): ${pl ? `a ${fx(pl.a, 4)}, b ${fx(pl.b, 2)}` : '<b>no plane</b> (too few rail pixels / no corridor)'}.<br>
      Standing fraction (share of box pixels with q >= 0.5): GT ${sf.length ? esc(sf.join('; ')) : 'n/a'}; probes ${sp.length ? esc(sp.join('; ')) : 'n/a'}.<br><span class="muted">score.py found no depth threshold meeting the fit rule ("none meets the rule"), so depth has no hit/miss outcome.</span></p>`);
  }
  // raw detections
  const dk = Object.keys(c.dets);
  P.push(`<h3>Raw detector outputs (score >= 0.05 floor from run_models.py)</h3>` + (dk.length ? dk.map((k) => {
    const arr = c.dets[k];
    return `<details><summary>${esc(D.short[k])} <span class="muted">${esc(k)}</span>: ${arr.length} boxes, ${arr.filter(([l, sc, b]) => b[3] - b[1] >= 8 && sc >= thrFor(k, l)).length} above fitted threshold</summary>
      <table><tr><th>label</th><th>score</th><th>box x0,y0,x1,y1</th><th>h</th></tr>${arr.map(([l, sc, b]) => `<tr><td>${esc(l)}</td><td class="${sc >= (thrMode === 'raw' ? rawThr : thrFor(k, l)) ? '' : 'muted'}">${sc.toFixed(3)}</td><td class="mono">${b.map((x) => x.toFixed(0)).join(',')}</td><td>${(b[3] - b[1]).toFixed(0)}</td></tr>`).join('')}</table></details>`;
  }).join('') : '<p class="muted">none</p>') + (c.sec ? `<p class="muted">per-image inference s: ${Object.entries(c.sec).map(([k, v]) => `${esc(k)} ${fx(v, 3)}`).join(', ')}</p>` : ''));
  $('#s-panel').innerHTML = P.join('');
}

// ------------------------------------------------------------------ summary
function wilson(k, n) { if (!n) return [NaN, NaN]; const z = 1.96, p = k / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [Math.max(0, c - h), Math.min(1, c + h)]; }
function cmpCell(k, n, ref) {
  const mine = n ? (k / n) : null;
  const txt = n ? `${(k / n).toFixed(2)} <span class="muted">(${k}/${n})</span>` : 'n/a (n=0)';
  if (!ref) return `<td class="num">${txt}<br><span class="muted">no score.md cell</span></td>`;
  const same = ref.n === n && (ref.rate == null ? mine == null : mine != null && Math.abs(ref.rate - mine) < 0.0051);
  return same ? `<td class="num" title="matches score.md">${txt}</td>` :
    `<td class="num bad" title="differs from score.md">${txt}<br>score.md: ${ref.rate == null ? 'n/a' : ref.rate.toFixed(2)} (n=${ref.n})</td>`;
}
let sumState = { split: 'test', mism: 0, checked: 0 };
function renderSummary() {
  const sp = sumState.split;
  sumState.mism = 0; sumState.checked = 0;
  const H = [];
  const ref = D.ref;
  H.push(`<div class="summary"><p class="note">Numbers below are re-aggregated in the browser from the per-sample records (which come from score.py's own per-image pass), then compared with the committed <code>eval/vision_compare/results/score.md</code> (primary report: pilot-seen test images excluded by image). A highlighted cell shows both values. Rerun of score.py on the local outputs gives a score.md ${D.rerun_identical === true ? '<span class="ok">byte-identical</span> to' : D.rerun_identical === false ? '<span class="warn">DIFFERENT from</span>' : '(not compared) vs'} the committed one.</p>
    <label>Split <select id="sum-split"><option value="test">test (held-out)</option><option value="fit">fit</option></select></label> <span id="sum-check"></span>`);
  // thresholds
  const tk = Object.keys(D.thr).sort();
  H.push('<h2>1. Fitted thresholds (fit split)</h2><table><tr><th>cue|group</th><th>dashboard (score.py run)</th><th>score.md §1</th><th>score.json</th></tr>' + tk.map((k) => {
    const a = D.thr[k], b = ref.thresholds[k], c = D.ref_thr_json[k];
    const ok = a === b && a === c; sumState.checked++; if (!ok) sumState.mism++;
    return `<tr><td class="mono">${esc(k)}</td><td class="num ${ok ? '' : 'bad'}">${a == null ? 'none' : a}</td><td class="num">${b == null ? 'none' : b}</td><td class="num">${c == null ? 'none' : c}</td></tr>`;
  }).join('') + '</table>');
  // recall per dataset
  for (const ds of ['railgoerl24', 'osdar23']) {
    const rows = D.samples.filter((s) => s.ds === ds && s.split === sp).flatMap((s) => s.gtr.filter((g) => g.g === 'person'));
    const R = ref.recall[`${ds}|${sp}`] || {};
    H.push(`<h2>2. Person recall by box height: ${ds}, split ${sp}</h2><p class="note">Cue at its fitted person threshold; score.md §2 cites the same table.</p><table><tr><th>cue</th>${D.bins.map((b) => `<th>${b} px</th>`).join('')}</tr>` +
      D.cues.map((c) => {
        if (D.thr[c + '|person'] == null) return `<tr><td>${esc(c)}</td><td colspan="5">no threshold</td></tr>`;
        return `<tr><td>${esc(D.short[c])} <span class="muted">${esc(c)} @ ${D.thr[c + '|person']}</span></td>` + D.bins.map((b) => {
          const rr = rows.filter((g) => g.b === b && c in g.hp), k = rr.filter((g) => g.hp[c]).length;
          const rf = R[c] ? R[c][b] : null; sumState.checked++;
          const cell = cmpCell(k, rr.length, rf); if (cell.includes('bad')) sumState.mism++;
          return cell;
        }).join('') + '</tr>';
      }).join('') + '</table>');
  }
  // FD
  const ext = ['railgoerl24', 'osdar23'];
  const fr = D.samples.filter((s) => ext.includes(s.ds) && s.split === sp && s.corr).length;
  const frRef = ext.reduce((a, d) => a + (D.frames[`${d}|${sp}`] || 0), 0);
  const perDs = (c, g, ds, band) => {
    const ss = D.samples.filter((s) => ds.includes(s.ds) && s.split === sp);
    const n = ss.reduce((a, s) => a + s.fd.filter((d) => d[0] === c && d[1] === g && d[2] === band).length, 0);
    const f = ss.filter((s) => s.corr).length;
    return f ? 100 * n / f : NaN;
  };
  H.push(`<h2>3. False detections on the clear corridor per 100 frames, split ${sp}</h2><p class="note">Pooled RailGoerl24 + OSDaR23 (as score.md §4): ${fr} corridor frames here, ${frRef} in score.py's count${fr === frRef ? '' : ' <span class="warn">differs</span>'}. Per-dataset columns for 0-100 m are dashboard-only (no score.md reference).</p>
    <table><tr><th>cue</th><th>group</th><th>thr</th>${D.bands.map((b) => `<th>${b} m</th>`).join('')}<th>0-100 RG24 only</th><th>0-100 OSDaR23 only</th></tr>` +
    D.cues.flatMap((c) => ['person', 'objq', 'any'].map((g) => {
      const t = D.thr[c + '|' + g]; if (t == null) return '';
      const rf = (ref.fd[sp] || {})[c + '|' + g] || {};
      return `<tr><td>${esc(D.short[c])}</td><td>${g}</td><td>${t}</td>` + D.bands.map((b) => {
        const v = perDs(c, g, ext, b), r = rf[b]; sumState.checked++;
        const ok = r != null && Math.abs(r - v) < 0.0051;
        if (!ok) sumState.mism++;
        return `<td class="num ${ok ? '' : 'bad'}">${fx(v)}${ok ? '' : `<br>score.md: ${r == null ? 'n/a' : fx(r)}`}</td>`;
      }).join('') + `<td class="num">${fx(perDs(c, g, ['railgoerl24'], '0-100'))}</td><td class="num">${fx(perDs(c, g, ['osdar23'], '0-100'))}</td></tr>`;
    })).join('') + '</table>');
  // VLM / probe rates
  const kinds = [['haz_person', (p) => p.kind === 'hazard' && p.group === 'person'], ['haz_object', (p) => p.kind === 'hazard' && p.group !== 'person'], ['clear', (p) => p.kind === 'clear'], ['structure', (p) => p.kind === 'structure']];
  const prs = D.samples.flatMap((s) => s.prs).filter((p) => p.split === sp);
  H.push(`<h2>4. Probe yes / hit rates, split ${sp}</h2><p class="note">VLMs: q1 at the fitted q1 threshold; frame cues: "any" group at the fitted "any" threshold (score.md §6). Hazard: higher is better; clear and structure: lower is better. SmolVLM covers only its 328 answered probes.</p>
    <table><tr><th>cue</th><th>thr</th><th>hazard persons</th><th>hazard objects</th><th>clear corridor</th><th>structures</th></tr>` +
    [...D.cues, ...D.vlms].map((c) => {
      const isV = c.startsWith('vlm'), key = isV ? c + ':q1' : c + ':any', t = D.thr[isV ? c + '|q1' : c + '|any'];
      if (t == null) return '';
      const rf = (ref.probes[sp] || {})[key] || {};
      return `<tr><td>${esc(D.short[c])} <span class="muted">${esc(key)}</span></td><td>${t}</td>` + kinds.map(([kn, f]) => {
        const pp = prs.filter((p) => f(p) && c in p.yes), k = pp.filter((p) => p.yes[c]).length; sumState.checked++;
        const cell = cmpCell(k, pp.length, rf[kn]); if (cell.includes('bad')) sumState.mism++;
        return cell;
      }).join('') + '</tr>';
    }).join('') + '</table>');
  // latency
  H.push('<h2>5. Latency on the T4 (ms; first 5 latency frames dropped)</h2><p class="note">Recomputed by build_dashboard.py from runs/vision_compare/out/*_lat.jsonl (frame models) and the per-probe q1 seconds (VLMs); compared with score.md §8.</p><table><tr><th>model</th><th>dtype</th><th>alone median</th><th>alone p95</th><th>M2F crop p95</th><th>M2F crop + model p95</th><th>verdict (score.md §9)</th></tr>' +
    Object.entries(D.lat).map(([k, v]) => {
      const r = ref.latency[k] || {};
      const c = (a, b) => { sumState.checked++; const ok = b != null && Math.abs(a - b) <= 0.5 + 1e-9; /* score.md prints whole ms */ if (!ok) sumState.mism++; return `<td class="num ${ok ? '' : 'bad'}">${fx(a, 0)}${ok ? '' : `<br>score.md: ${b == null ? '-' : fx(b, 0)}`}</td>`; };
      const vd = Object.entries(ref.verdicts).filter(([kk]) => kk.split(':')[0] === k).map(([kk, vv]) => `${esc(kk)}: ${esc(vv)}`).join('<br>');
      return `<tr><td>${esc(k)}</td><td>${esc((D.metas[k] || {}).dtype || '?')}</td>${c(v.alone_med, r.alone_med)}${c(v.alone_p95, r.alone_p95)}` +
        (v.pair_p95 != null ? `${c(v.m2f_crop_p95, r.m2f_crop_p95)}${c(v.pair_p95, r.pair_p95)}` : '<td>-</td><td>-</td>') + `<td>${vd}</td></tr>`;
    }).join('') + '</table>');
  H.push(`<h2>6. Stage coverage</h2><table><tr><th>stage</th><th>items</th><th>truncated</th><th>dtype</th><th>model</th></tr>${Object.entries(D.metas).map(([k, m]) => `<tr><td>${esc(k)}</td><td class="num">${m.n_new}</td><td>${m.truncated ? '<span class="warn">yes</span>' : 'no'}</td><td>${esc(m.dtype)}</td><td class="mono">${esc((m.model || [])[0])}</td></tr>`).join('')}</table>
    <p class="note">Note: score.py groups labels by exact string (person / child = person group). GroundingDINO often returns merged phrases such as "person child" (about 7 300 raw boxes), which score.py counts in the object-query group, not the person group; this is visible in the raw outputs of the scene view and likely depresses GDINO's person recall. Reported as observed, nothing re-scored.</p></div>`);
  $('#summary').innerHTML = H.join('');
  $('#sum-split').value = sp;
  $('#sum-check').innerHTML = sumState.mism ? `<span class="warn">${sumState.mism} of ${sumState.checked} compared cells differ from score.md (highlighted)</span>` : `<span class="ok">all ${sumState.checked} compared cells match score.md</span>`;
}

// ------------------------------------------------------------------ help
function initFlagsHelp() {
  $('#flags-help').innerHTML = '<dl>' + Object.entries(FLAG_INFO).map(([k, [col, name, rule]]) => `<dt><span class="chip" style="background:${col}">${esc(name)}</span> <span class="mono muted">${k}</span></dt><dd>${esc(rule)}</dd>`).join('') +
    '</dl><p class="muted">Thresholds are the ones score.py fits on the fit split (section 1 of score.md). Hits and false detections are taken from score.py\'s own per-image pass, so a flag never uses a different matching rule than the scores. Per-model outcome cells: k/n = GT persons hit at the person threshold; FDn = corridor false detections + clear-probe fires; VLM H = hazard probes answered yes, C = clear probes answered yes; "cut" = no output because the stage was truncated.</p>';
}

// ------------------------------------------------------------------ events
function initEvents() {
  window.addEventListener('hashchange', route);
  $('#btn-theme').onclick = () => setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
  $('#btn-flags').onclick = () => $('#dlg-flags').showModal();
  $('#btn-keys').onclick = () => $('#dlg-keys').showModal();
  ['#f-search', '#f-sc', '#f-split', '#f-bin', '#f-flag', '#f-model', '#f-outcome'].forEach((s) => $(s).addEventListener('input', () => applyFilters()));
  $('#f-ds').addEventListener('input', () => { updateScenarios(); applyFilters(); });
  $('#f-grid').addEventListener('change', renderTable);
  $('#f-reset').onclick = () => { ['#f-search', '#f-ds', '#f-split', '#f-bin', '#f-flag', '#f-model'].forEach((s) => { $(s).value = ''; }); $('#f-outcome').value = 'any'; updateScenarios(); $('#f-sc').value = ''; applyFilters(false); };
  $('#table-wrap').addEventListener('click', (e) => {
    const th = e.target.closest('th[data-k]');
    if (th) { const k = th.dataset.k; if (sortKey === k) sortDir = -sortDir; else { sortKey = k; sortDir = 1; } sortView(); renderTable(); return; }
    const row = e.target.closest('[data-k]');
    if (row) { setSel(+row.dataset.k); }
  });
  $('#table-wrap').addEventListener('dblclick', (e) => { const row = e.target.closest('[data-k]:not(th)'); if (row) { setSel(+row.dataset.k); openSel(); } });
  $('#s-prev').onclick = () => go(selIdx - 1);
  $('#s-next').onclick = () => go(selIdx + 1);
  $('#z-in').onclick = () => zoomAt(1.5);
  $('#z-out').onclick = () => zoomAt(1 / 1.5);
  $('#z-fit').onclick = fit;
  $('#layers').addEventListener('input', (e) => {
    const t = e.target;
    if (t.dataset.layer) { layerOn[t.dataset.layer] = t.checked; drawScene(); }
    else if (t.id === 'depth-op') { depthOpacity = +t.value; drawScene(); }
    else if (t.id === 'thr-mode') { thrMode = t.value; renderLayers(); drawScene(); if (cur) renderPanel(D.byId[cur.id], cur); }
    else if (t.id === 'raw-thr') { rawThr = +t.value; $('#raw-thr-v').textContent = rawThr; if (thrMode === 'raw') drawScene(); }
  });
  $('#summary').addEventListener('input', (e) => { if (e.target.id === 'sum-split') { sumState.split = e.target.value; renderSummary(); } });
  const vp = $('#viewport');
  vp.addEventListener('wheel', (e) => { e.preventDefault(); const r = vp.getBoundingClientRect(); zoomAt(e.deltaY < 0 ? 1.2 : 1 / 1.2, e.clientX - r.left, e.clientY - r.top); }, { passive: false });
  let drag = null;
  vp.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, tx: Z.tx, ty: Z.ty }; vp.setPointerCapture(e.pointerId); vp.classList.add('drag'); });
  vp.addEventListener('pointermove', (e) => { if (!drag) return; Z.tx = drag.tx + e.clientX - drag.x; Z.ty = drag.ty + e.clientY - drag.y; applyZ(); });
  vp.addEventListener('pointerup', () => { drag = null; vp.classList.remove('drag'); });
  window.addEventListener('resize', () => { if (!$('#view-scene').hidden) fit(); });
  document.addEventListener('keydown', onKey);
}
function openSel() { if (view.length) location.hash = '#/scene/' + encodeURIComponent(D.samples[view[selIdx]].id); }
function onKey(e) {
  if (e.target.matches('input[type=search], input[type=text], select') || document.querySelector('dialog[open]')) {
    if (e.key === 'Escape' && e.target.matches('input, select')) e.target.blur();
    return;
  }
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const scene = !$('#view-scene').hidden;
  const k = e.key;
  if (k === 'j' || k === 'ArrowDown' || (scene && k === 'ArrowRight')) { e.preventDefault(); go(selIdx + 1); }
  else if (k === 'k' || k === 'ArrowUp' || (scene && k === 'ArrowLeft')) { e.preventDefault(); go(selIdx - 1); }
  else if ((k === 'Enter' || k === 'o') && !scene) { e.preventDefault(); openSel(); }
  else if (k === 'Escape') { location.hash = '#/table'; }
  else if (k === '/') { e.preventDefault(); location.hash = '#/table'; $('#f-search').focus(); }
  else if (k === 's') { location.hash = '#/summary'; }
  else if (scene && (k === '+' || k === '=')) zoomAt(1.5);
  else if (scene && k === '-') zoomAt(1 / 1.5);
  else if (scene && k === '0') fit();
  else if (scene && (k === 'g' || k === 'p' || /^[1-8]$/.test(k))) {
    const key = k === 'g' ? 'gt' : k === 'p' ? 'probes' : (+k <= 6 ? 'det:' + D.cues.filter((c) => c !== 'm2f' && c !== 'oneformer')[+k - 1] : (k === '7' ? 'm2f' : 'oneformer'));
    layerOn[key] = !layerOn[key]; renderLayers(); drawScene();
  }
}
boot();
