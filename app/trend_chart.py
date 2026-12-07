"""The Tracker's main chart: a small SVG chart drawn in the browser, so that a change animates.

When a scan is clicked in or out, the trend line, its ranges and the next-scan paths glide to their
new place, the old trend fades out as a faint ghost, and the clicked dot pulses. Everything it draws
is computed in Python (tracker.py) and passed in as numbers; this file only draws it.
Uses Streamlit's components v2 (st.components.v2), which keeps the chart on the page between runs.
"""
from __future__ import annotations

from typing import Any, Callable

import streamlit as st

THREE_URL = "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js"   # same file as three_views.THREE

CSS = """
:host { display: block; }
.wrap { position: relative; width: 100%; height: var(--h, 430px); user-select: none; -webkit-user-select: none;
  font-family: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  -webkit-tap-highlight-color: transparent; }
svg { display: block; width: 100%; height: 100%; overflow: visible; }
text { font-size: 11px; fill: #6B5E52; }
.tx text { fill: #6E3F66; font-size: 10px; }
.pt { cursor: default; }
.pt.click { cursor: pointer; }
.pt .shape { transform-box: fill-box; transform-origin: center; transition: transform .15s ease, opacity .2s; }
.pt.click:hover .shape { transform: scale(1.3); }
.pt .shape.bump { animation: bump .5s cubic-bezier(.3,1.6,.5,1); }
@keyframes bump { 0% { transform: scale(.35); } 100% { transform: scale(1); } }
.pulse { fill: none; stroke-width: 2.5; vector-effect: non-scaling-stroke; transform-box: fill-box; transform-origin: center;
  animation: pulse .75s ease-out forwards; pointer-events: none; }
@keyframes pulse { from { transform: scale(1); opacity: .75; } to { transform: scale(4.2); opacity: 0; } }
.intro .draw { stroke-dasharray: 1; stroke-dashoffset: 1; animation: draw 1.1s .25s ease-in-out forwards; }
.intro .fade { opacity: 0; animation: fade .9s .5s ease forwards; }
.intro .pt .shape { animation: popin .45s cubic-bezier(.3,1.5,.5,1) both; }
@keyframes draw { to { stroke-dashoffset: 0; } }
@keyframes fade { to { opacity: 1; } }
@keyframes popin { from { transform: scale(0); opacity: 0; } to { transform: scale(1); opacity: 1; } }
.tip { position: absolute; pointer-events: none; background: #FFFDF9; border: 1px solid #E4DCCB; border-radius: 10px;
  padding: .45rem .6rem; font-size: 12px; line-height: 1.45; color: #2B231C; box-shadow: 0 6px 18px rgba(43,35,28,.12);
  opacity: 0; transform: translateY(4px); transition: opacity .15s, transform .15s; white-space: nowrap; z-index: 2; }
.tip.on { opacity: 1; transform: none; }
.tip b { font-weight: 650; }
.tip .k { color: #6B5E52; }
.tip .act { color: #2F4868; margin-top: .15rem; }
@media (prefers-reduced-motion: reduce) {
  .pt .shape, .pulse, .intro .draw, .intro .fade, .intro .pt .shape { animation: none !important; transition: none !important; }
  .intro .draw { stroke-dashoffset: 0; }
  .intro .fade { opacity: 1; }
}
"""

JS = r"""
const NS = 'http://www.w3.org/2000/svg';
const M = { l: 46, r: 14, t: 12, b: 30 };
const DUR = 750;
const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const STAR = 'M0,-1L0.24,-0.33L0.95,-0.31L0.38,0.12L0.59,0.81L0,0.4L-0.59,0.81L-0.38,0.12L-0.95,-0.31L-0.24,-0.33Z';
const reduced = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const lerp = (a, b, t) => a + (b - a) * t;

function el(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs || {}) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}

function init(root) {
  const S = { w: 600, uid: 'c' + Math.random().toString(36).slice(2, 8), pts: new Map(), ghost: null };
  const wrap = document.createElement('div');
  wrap.className = 'wrap intro';
  root.appendChild(wrap);
  const svg = el('svg', {}, wrap);
  const defs = el('defs', {}, svg);
  const cp = el('clipPath', { id: S.uid }, defs);
  S.clipRect = el('rect', {}, cp);
  S.g = {};
  for (const n of ['grid', 'axis', 'tx', 'band', 'fan', 'ghost', 'line', 'paths', 'r90', 'healthy', 'pts', 'fx']) {
    S.g[n] = el('g', { class: n }, svg);
  }
  for (const n of ['band', 'fan', 'ghost', 'line', 'paths', 'healthy']) S.g[n].setAttribute('clip-path', `url(#${S.uid})`);
  S.band = el('path', { fill: '#2F4868', 'fill-opacity': .07, class: 'fade' }, S.g.band);
  S.fan = el('path', { fill: '#9B3A2E', 'fill-opacity': .11, class: 'fade' }, S.g.fan);
  S.ghostPath = el('path', { fill: 'none', stroke: '#9B3A2E', 'stroke-width': 2.2, 'stroke-dasharray': '5 5', opacity: 0 }, S.g.ghost);
  S.line = el('path', { fill: 'none', stroke: '#9B3A2E', 'stroke-width': 3, 'stroke-linecap': 'round', pathLength: 1, class: 'draw' }, S.g.line);
  S.paths = {
    today: el('path', { fill: 'none', stroke: '#9B3A2E', 'stroke-width': 2, 'stroke-dasharray': '2 3', class: 'fade' }, S.g.paths),
    rise: el('path', { fill: 'none', stroke: '#9B3A2E', 'stroke-width': 2, 'stroke-dasharray': '7 4', class: 'fade' }, S.g.paths),
    level: el('path', { fill: 'none', stroke: '#4C7A5C', 'stroke-width': 2, 'stroke-dasharray': '7 4', class: 'fade' }, S.g.paths),
  };
  S.r90 = el('line', { stroke: '#6B5E52', 'stroke-dasharray': '2 3', class: 'fade' }, S.g.r90);
  S.r90t = el('text', { 'text-anchor': 'end', class: 'fade' }, S.g.r90);
  S.healthy = el('path', { fill: 'none', stroke: '#A49B8F', 'stroke-width': 1.4 }, S.g.healthy);
  S.healthyDots = el('g', {}, S.g.healthy);
  S.tip = document.createElement('div');
  S.tip.className = 'tip';
  wrap.appendChild(S.tip);
  S.wrap = wrap;
  new ResizeObserver(() => {
    const w = wrap.clientWidth;
    if (w && Math.abs(w - S.w) > .5) { S.w = w; if (S.shown) draw(S, mixed(S.shown, S.shown, 1)); }
  }).observe(wrap);
  S.w = wrap.clientWidth || 600;
  setTimeout(() => wrap.classList.remove('intro'), 2200);
  return S;
}

function norm(d) {
  const f = Object.assign({}, d);
  f.ptMap = new Map((d.pts || []).map(p => [p.d, p]));
  return f;
}

// ----- interpolation between two frames -----
function arr(A, B, t) {
  if (A && B && A.length === B.length) return { v: B.map((row, i) => row.map((x, j) => lerp(A[i][j], x, t))), op: 1 };
  if (B) return { v: B, op: A ? 1 : t };
  if (A) return { v: A, op: 1 - t };
  return { v: null, op: 0 };
}

function mixed(A, B, t) {
  const f = { x0: lerp(A.x0, B.x0, t), x1: lerp(A.x1, B.x1, t), ytop: lerp(A.ytop, B.ytop, t), B: B };
  for (const k of ['line', 'band', 'fan', 'healthy']) f[k] = arr(A[k], B[k], t);
  f.paths = {};
  for (const k of ['today', 'rise', 'level']) f.paths[k] = arr(A.paths && A.paths[k], B.paths && B.paths[k], t);
  if (A.r90 && B.r90) f.r90 = { d: lerp(A.r90.d, B.r90.d, t), label: B.r90.label, op: 1 };
  else if (B.r90) f.r90 = { d: B.r90.d, label: B.r90.label, op: t };
  else if (A.r90) f.r90 = { d: A.r90.d, label: A.r90.label, op: 1 - t };
  f.pts = [];
  const keys = new Set([...A.ptMap.keys(), ...B.ptMap.keys()]);
  for (const k of keys) {
    const a = A.ptMap.get(k), b = B.ptMap.get(k);
    if (a && b) f.pts.push(Object.assign({}, b, { v: lerp(a.v, b.v, t), op: 1 }));
    else if (b) f.pts.push(Object.assign({}, b, { op: t }));
    else f.pts.push(Object.assign({}, a, { op: 1 - t, gone: true }));
  }
  f.tx = B.tx || [];
  return f;
}

// ----- drawing -----
function scales(S, f) {
  const W = S.w, H = S.h;
  const X = d => M.l + (d - f.x0) / ((f.x1 - f.x0) || 1) * (W - M.l - M.r);
  const Y = v => H - M.b - v / (f.ytop || 1) * (H - M.t - M.b);
  return { W, H, X, Y };
}

function linePath(v, X, Y) { return v && v.length ? 'M' + v.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join('L') : ''; }
function areaPath(v, X, Y) {
  if (!v || !v.length) return '';
  const top = v.map(p => X(p[0]).toFixed(1) + ',' + Y(p[2]).toFixed(1));
  const bot = v.slice().reverse().map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1));
  return 'M' + top.join('L') + 'L' + bot.join('L') + 'Z';
}

function shapePath(st) {
  const r = Math.sqrt(st.z / Math.PI);
  if (st.sh === 'diamond') { const q = r * 1.3; return `M0,${-q}L${q},0L0,${q}L${-q},0Z`; }
  if (st.sh === 'x') { const q = r * .78; return `M${-q},${-q}L${q},${q}M${-q},${q}L${q},${-q}`; }
  if (st.sh === 'star') { const q = r * 1.25; return STAR.replace(/-?\d*\.?\d+/g, n => (parseFloat(n) * q).toFixed(2)); }
  return `M${-r},0a${r},${r} 0 1,0 ${2 * r},0a${r},${r} 0 1,0 ${-2 * r},0`;
}

function dayDate(surgery, d) { const t = new Date(surgery + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() + Math.round(d)); return t; }
function fmtDay(surgery, d) { const t = dayDate(surgery, d); return `${String(t.getUTCDate()).padStart(2, '0')} ${MON[t.getUTCMonth()]} ${t.getUTCFullYear()}`; }

function niceStep(span) {
  const raw = span / 5, p = Math.pow(10, Math.floor(Math.log10(raw)));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= raw) return m * p;
  return 10 * p;
}

function drawAxes(S, f, X, Y, W, H, data) {
  let g = '', a = '';
  const step = niceStep(f.ytop), nd = Math.abs(step - Math.round(step)) < 1e-9 ? 0 : (Math.abs(step * 10 - Math.round(step * 10)) < 1e-9 ? 1 : 2);
  for (let v = 0; v <= f.ytop + 1e-9; v += step) {
    const y = Y(v).toFixed(1);
    g += `<line x1="${M.l}" x2="${W - M.r}" y1="${y}" y2="${y}" stroke="#F0EADF"/>`;
    a += `<text x="${M.l - 7}" y="${y}" dy=".32em" text-anchor="end">${v.toFixed(nd)}</text>`;
  }
  const s0 = dayDate(data.surgery, f.x0), s1 = dayDate(data.surgery, f.x1);
  let last = -1e9;
  for (let yr = s0.getUTCFullYear(); yr <= s1.getUTCFullYear(); yr++) {
    for (let m = 0; m < 12; m += 4) {
      const t = Date.UTC(yr, m, 1);
      const d = (t - Date.parse(data.surgery + 'T00:00:00Z')) / 864e5;
      if (d < f.x0 || d > f.x1) continue;
      const x = X(d);
      g += `<line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${M.t}" y2="${H - M.b}" stroke="#F0EADF"/>`;
      if (x - last >= 70) { a += `<text x="${x.toFixed(1)}" y="${H - M.b + 18}" text-anchor="middle">${MON[m]} ${yr}</text>`; last = x; }
    }
  }
  a += `<line x1="${M.l}" x2="${W - M.r}" y1="${H - M.b}" y2="${H - M.b}" stroke="#E4DCCB"/>`;
  a += `<line x1="${M.l}" x2="${M.l}" y1="${M.t}" y2="${H - M.b}" stroke="#E4DCCB"/>`;
  a += `<text transform="translate(12,${(M.t + H - M.b) / 2}) rotate(-90)" text-anchor="middle">${data.unit}</text>`;
  S.g.grid.innerHTML = g;
  S.g.axis.innerHTML = a;
  let tx = '';
  for (const t of f.tx) {
    const x = X(t.d).toFixed(1);
    tx += `<line x1="${x}" x2="${x}" y1="${M.t}" y2="${H - M.b}" stroke="#6E3F66" stroke-dasharray="2 3" stroke-opacity=".5"/>`;
    if (t.label) tx += `<text transform="translate(${(X(t.d) - 4).toFixed(1)},${M.t + 2}) rotate(-90)" text-anchor="end">${t.label}</text>`;
  }
  S.g.tx.innerHTML = tx;
}

function setPath(p, d, op) { p.setAttribute('d', d); p.style.opacity = d ? op : 0; }

function draw(S, f) {
  const data = f.B;
  S.h = data.h;
  S.wrap.style.setProperty('--h', data.h + 'px');
  const { W, H, X, Y } = scales(S, f);
  S.clipRect.setAttribute('x', M.l); S.clipRect.setAttribute('y', M.t);
  S.clipRect.setAttribute('width', Math.max(W - M.l - M.r, 0)); S.clipRect.setAttribute('height', H - M.t - M.b);
  drawAxes(S, f, X, Y, W, H, data);
  setPath(S.band, areaPath(f.band.v, X, Y), f.band.op);
  setPath(S.fan, areaPath(f.fan.v, X, Y), f.fan.op);
  setPath(S.line, linePath(f.line.v, X, Y), f.line.op);
  for (const k of ['today', 'rise', 'level']) setPath(S.paths[k], linePath(f.paths[k].v, X, Y), f.paths[k].op);
  setPath(S.healthy, linePath(f.healthy.v, X, Y), f.healthy.op);
  S.healthyDots.innerHTML = (f.healthy.v || []).map(p => `<circle cx="${X(p[0]).toFixed(1)}" cy="${Y(p[1]).toFixed(1)}" r="2.5" fill="#A49B8F"/>`).join('');
  S.healthyDots.style.opacity = f.healthy.op;
  if (f.r90) {
    const x = X(f.r90.d).toFixed(1);
    for (const [k, v] of Object.entries({ x1: x, x2: x, y1: M.t, y2: H - M.b })) S.r90.setAttribute(k, v);
    S.r90t.setAttribute('x', X(f.r90.d) - 4); S.r90t.setAttribute('y', H - M.b - 5);
    S.r90t.textContent = f.r90.label;
    S.g.r90.style.opacity = f.r90.op;
  } else S.g.r90.style.opacity = 0;
  if (S.ghost) {
    S.ghostPath.setAttribute('d', linePath(S.ghost.v, X, Y));
    S.ghostPath.setAttribute('opacity', S.ghost.op);
  }
  // points, kept by scan day so hover and click stay attached through an animation
  const seen = new Set();
  for (const p of f.pts) {
    let g = S.pts.get(p.d);
    if (!g) {
      g = el('g', { class: 'pt' }, S.g.pts);
      el('circle', { r: 14, fill: 'transparent', class: 'hit' }, g);
      g.shape = el('path', { class: 'shape' }, g);
      g.addEventListener('pointerenter', () => tipOn(S, g));
      g.addEventListener('pointerleave', () => S.tip.classList.remove('on'));
      g.addEventListener('click', () => onClick(S, g));
      S.pts.set(p.d, g);
    }
    seen.add(p.d);
    g.p = p;
    const st = (S.flipped && S.flipped.has(p.d) && p.alt) ? p.alt : p.st;
    g.classList.toggle('click', !!p.c);
    g.setAttribute('transform', `translate(${X(p.d).toFixed(1)},${Y(p.v).toFixed(1)})`);
    g.style.opacity = p.op;
    g.style.pointerEvents = p.gone ? 'none' : '';
    const sig = st.sh + st.f + st.s + st.z;
    if (g.sig !== sig) {
      g.shape.setAttribute('d', shapePath(st));
      g.shape.setAttribute('fill', st.sh === 'x' ? 'none' : st.f);
      g.shape.setAttribute('stroke', st.s);
      g.shape.setAttribute('stroke-width', st.sh === 'x' ? 2.4 : 2.2);
      g.shape.setAttribute('stroke-linecap', 'round');
      if (g.sig && !reduced()) { g.shape.classList.remove('bump'); void g.shape.getBBox(); g.shape.classList.add('bump'); }
      g.sig = sig;
    }
  }
  for (const [k, g] of S.pts) if (!seen.has(k)) { g.remove(); S.pts.delete(k); }
}

function tipOn(S, g) {
  const p = g.p, data = S.target;
  if (!p || !data) return;
  const val = p.v.toFixed(data.nd) + (data.unit === 'mL' ? ' mL' : '');
  S.tip.innerHTML = `<b>${fmtDay(data.surgery, p.d)}</b> · ${val}<div class="k">${p.label}${p.notes ? ' · ' + p.notes : ''}</div>`
    + (p.act ? `<div class="act">${p.act}</div>` : '');
  const box = g.getBoundingClientRect(), wb = S.wrap.getBoundingClientRect();
  let x = box.left - wb.left + box.width / 2 + 14, y = box.top - wb.top - 8;
  S.tip.style.left = '0px'; S.tip.style.top = '0px';
  const tw = S.tip.offsetWidth, th = S.tip.offsetHeight;
  if (x + tw > wb.width) x = box.left - wb.left - tw - 6;
  y = Math.max(0, Math.min(y - th / 2, wb.height - th));
  S.tip.style.left = Math.max(0, x) + 'px'; S.tip.style.top = y + 'px';
  S.tip.classList.add('on');
}

function onClick(S, g) {
  const p = g.p;
  if (!p || !p.c) return;
  // answer the click at once: pulse, and show the dot's new look before the numbers come back
  if (!reduced()) {
    const box = g.getCTM();
    const c = el('circle', { cx: box.e, cy: box.f, r: 7, class: 'pulse', stroke: p.alt ? p.alt.s === '#FFFFFF' ? '#2F4868' : p.alt.s : '#2F4868' }, S.g.fx);
    c.addEventListener('animationend', () => c.remove());
  }
  S.flipped = S.flipped || new Set();
  if (S.flipped.has(p.d)) S.flipped.delete(p.d); else S.flipped.add(p.d);
  S.tip.classList.remove('on');
  draw(S, mixed(S.shown, S.shown, 1));
  S.setTrigger('flip', p.d);
}

function animate(S) {
  const from = S.shown, to = S.target;
  if (S.raf) cancelAnimationFrame(S.raf);
  S.flipped = null;
  const lineMoved = from.line && to.line && JSON.stringify(from.line) !== JSON.stringify(to.line);
  if (lineMoved && !reduced()) S.ghost = { v: from.line, op: .55, t0: performance.now() };
  if (reduced()) { S.shown = to; draw(S, mixed(to, to, 1)); return; }
  const t0 = performance.now();
  const tick = now => {
    const t = Math.min((now - t0) / DUR, 1);
    if (S.ghost) {
      const k = (now - S.ghost.t0) / 2400;
      S.ghost.op = .5 * Math.max(0, 1 - k * k);
      if (k >= 1) { S.ghost = null; S.ghostPath.setAttribute('opacity', 0); }
    }
    draw(S, mixed(from, to, ease(t)));
    if (t < 1 || S.ghost) S.raf = requestAnimationFrame(tick);
    else S.raf = null;
  };
  S.shown = to;               // the frame we're heading to; a new one starts from here
  S.raf = requestAnimationFrame(tick);
}

// Fetch the 3D library while the page is idle, so switching to 3D is quick. Skipped on data saver.
function warm3d() {
  if (window.__otbWarm3d || (navigator.connection && navigator.connection.saveData)) return;
  window.__otbWarm3d = true;
  const go = () => { const l = document.createElement('link'); l.rel = 'modulepreload'; l.crossOrigin = 'anonymous';
    l.href = '__THREE__'; document.head.appendChild(l); };
  (window.requestIdleCallback || (f => setTimeout(f, 2500)))(go, { timeout: 6000 });
}

export default function (component) {
  warm3d();
  const { data, parentElement, setTriggerValue } = component;
  if (!data) return;
  let S = parentElement.__otb;
  if (!S) S = parentElement.__otb = init(parentElement);
  S.setTrigger = setTriggerValue;
  S.target = norm(data);
  if (!S.shown) { S.shown = S.target; S.lastData = data; draw(S, mixed(S.target, S.target, 1)); return; }
  if (JSON.stringify(S.lastData) === JSON.stringify(data)) {
    if (S.flipped) { S.flipped = null; draw(S, mixed(S.shown, S.shown, 1)); }
    return;
  }
  animate(S);
  S.lastData = data;
}
""".replace("__THREE__", THREE_URL)

_component = st.components.v2.component("otb_trend_chart", html="", css=CSS, js=JS)


def trend_chart(data: dict[str, Any], *, key: str, on_flip: Callable[[], None], height: int) -> Any:
    """Draw the chart. ``data`` holds every layer in days since surgery and the measure's units."""
    return _component(key=key, data=data, on_flip_change=on_flip, height=height)
