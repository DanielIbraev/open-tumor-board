"""Two optional 3D views, drawn in the browser with three.js (loaded from a CDN):

- brain3d: an engraved-style brain that turns slowly while a scan plane sweeps through it, one
  sweep per scan, stepping through the case's scan dates. The brain is a drawing made from noise,
  not a model of anyone's scan: no MRI file is read to make it.
- trend3d: the trend in depth. Each lane is one way of measuring the same scans (looser, main and
  stricter cut-off, and the healthy side), so turning it shows at a glance whether they agree.

Every number is computed in Python and passed in. Both views are opt-in; the 2D views stay the
default. Uses Streamlit's components v2, so a view stays on the page between runs.
"""
from __future__ import annotations

from typing import Any

import streamlit as st

THREE = "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js"

COMMON_CSS = """
:host { display: block; }
.wrap { position: relative; width: 100%; height: var(--h, 420px); overflow: hidden; border-radius: 12px;
  font-family: 'IM Fell English', 'Iowan Old Style', Palatino, Georgia, serif; color: #2B231C;
  touch-action: pan-y; user-select: none; -webkit-user-select: none; cursor: grab; }
.wrap.drag { cursor: grabbing; }
canvas { display: block; width: 100% !important; height: 100% !important; }
.msg { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center;
  padding: 1rem; font-style: italic; color: #5E5044; }
.hint { position: absolute; right: 12px; bottom: 10px; font-size: 12px; font-style: italic; color: #5E5044;
  opacity: .85; pointer-events: none; }
.fadein { animation: fadein .8s ease both; }
@keyframes fadein { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .fadein { animation: none; } }
.load { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; gap: 7px;
  font-size: 13px; font-style: italic; color: #5E5044; pointer-events: none; transition: opacity .45s ease; z-index: 1; }
.load.done { opacity: 0; }
.load i { width: 5px; height: 5px; border-radius: 50%; background: currentColor; opacity: .25; animation: blink 1.1s ease-in-out infinite; }
.load i:nth-of-type(2) { animation-delay: .18s; } .load i:nth-of-type(3) { animation-delay: .36s; }
@keyframes blink { 50% { opacity: .9; } }
"""

# ---------------------------------------------------------------------------------------------
BRAIN_CSS = COMMON_CSS + """
.wrap { background: #EFE6D2; box-shadow: inset 0 0 0 1.6px #2B231C, inset 0 0 0 7px #EFE6D2, inset 0 0 0 7.6px #2B231C; }
.cap { position: absolute; left: 16px; top: 12px; font-size: 12px; letter-spacing: .22em; color: #5E5044; }
.scan { position: absolute; left: 16px; bottom: 12px; right: 16px; display: flex; align-items: center; gap: 10px;
  flex-wrap: wrap; pointer-events: none; }
.scan .lab { font-size: 14px; font-style: italic; min-width: 12.5em; }
.scan .lab b { font-style: normal; color: #9B3A2E; }
.scan .lab.swap { animation: fadein .45s ease both; }
.dots { display: flex; gap: 5px; align-items: center; }
.dots i { width: 8px; height: 8px; border-radius: 50%; background: #2B231C; opacity: .3; transition: opacity .3s, transform .3s; }
.dots i.r { background: none; box-shadow: inset 0 0 0 2px #B5852A; }
.dots i.on { opacity: 1; transform: scale(1.45); }
.dots i.on:not(.r) { background: #9B3A2E; }
.note { position: absolute; right: 16px; top: 12px; font-size: 12px; font-style: italic; color: #5E5044; }
@media (max-width: 520px) { .scan .lab { min-width: 0; font-size: 13px; } .dots i { width: 6px; height: 6px; gap: 3px; }
  .note { left: 16px; right: auto; top: 30px; } }
"""

BRAIN_JS = r"""
const THREE_URL = '__THREE__';
const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const reduced = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

// Phones and tablets get lighter geometry and a lower pixel ratio, so the view is quick to draw.
const PHONE = (window.matchMedia && window.matchMedia('(pointer: coarse)').matches) || window.innerWidth < 700;
const nextFrame = () => new Promise(r => requestAnimationFrame(() => r()));
function loading(wrap, words) {
  const el = document.createElement('div'); el.className = 'load';
  el.innerHTML = `<span>${words}</span><i></i><i></i><i></i>`; wrap.appendChild(el); return el;
}
function makeRenderer(THREE) {
  const dpr = Math.min(window.devicePixelRatio || 1, PHONE ? 1.5 : 2);
  const r = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: PHONE ? 'low-power' : 'default' });
  r.setPixelRatio(dpr); return r;
}

// --- small deterministic 3D value noise, so the drawing is the same on every load ---
function hash(i, j, k) { const s = Math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return s - Math.floor(s); }
function vnoise(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  const xf = x - xi, yf = y - yi, zf = z - zi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf), w = zf * zf * (3 - 2 * zf);
  const l = (a, b, t) => a + (b - a) * t;
  const c = (a, b, d) => hash(xi + a, yi + b, zi + d);
  return l(l(l(c(0,0,0), c(1,0,0), u), l(c(0,1,0), c(1,1,0), u), v),
           l(l(c(0,0,1), c(1,0,1), u), l(c(0,1,1), c(1,1,1), u), v), w);
}
function gyri(x, y, z) {               // 0 in a crease (sulcus), rising to 1 on a fold (gyrus)
  const a = Math.abs(2 * vnoise(x * 3.4, y * 3.9, z * 3.1) - 1);
  const b = Math.abs(2 * vnoise(x * 6.8 + 5.2, y * 7.4, z * 6.1) - 1);
  return Math.min(a * 1.0, b * 1.8 + 0.12);
}

function hemisphere(THREE, side) {
  const g = new THREE.SphereGeometry(1, PHONE ? 150 : 220, PHONE ? 115 : 170);
  const p = g.attributes.position, n = p.count;
  const crease = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const ux = p.getX(i), uy = p.getY(i), uz = p.getZ(i);
    // lateral side round, medial side flat where the two halves meet
    const sx = side * ux < 0 ? ux * 0.14 : ux;
    let ex = sx * 0.6, ey = uy * 0.72, ez = uz * 1.02;
    if (ey < 0) ey *= 0.74;                                   // flatter base
    if (uy < 0 && uz > -0.1) ey -= 0.1 * Math.min(1, (uz + 0.1) / 0.6) * Math.max(0, side * ux);   // temporal lobe
    if (uz > 0.5) ey *= 0.95;                                 // frontal pole
    const gy = gyri(ux * 1.3 + side * 3.1, uy * 1.3, uz * 1.3);
    const lat = Math.max(0, side * ux);
    const sylvian = Math.exp(-Math.pow((uy + 0.08 + 0.32 * uz) / 0.05, 2)) * (uz > -0.3 ? 1 : 0) * Math.min(1, lat * 2);
    const central = Math.exp(-Math.pow((uz - 0.05 + 0.2 * uy) / 0.045, 2)) * (uy > -0.05 ? 1 : 0) * Math.min(1, lat * 2 + 0.3);
    const fold = Math.min(1, gy / 0.4);
    const d = 0.045 * fold - 0.05 * sylvian - 0.035 * central;
    const len = Math.hypot(ex, ey, ez) || 1;
    const k = 1 + d / len;
    p.setXYZ(i, ex * k + side * 0.045, ey * k + 0.08, ez * k);
    crease[i] = Math.min(gy, 1 - sylvian, 1 - central);
  }
  g.setAttribute('crease', new THREE.BufferAttribute(crease, 1));
  g.computeVertexNormals();
  return g;
}

function engraving(THREE, kind) {
  return new THREE.ShaderMaterial({
    uniforms: { uPlane: { value: 0 }, uDir: { value: 1 }, uKind: { value: kind }, uRes: { value: 1 } },
    vertexShader: `
      attribute float crease;
      varying float vC; varying vec3 vN; varying vec3 vL; varying vec3 vV;
      void main() {
        vC = crease; vL = position;
        vN = normalize(normalMatrix * normal);
        vec4 mv = modelViewMatrix * vec4(position, 1.0); vV = -mv.xyz;
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      uniform float uPlane; uniform float uDir; uniform float uKind; uniform float uRes;
      varying float vC; varying vec3 vN; varying vec3 vL; varying vec3 vV;
      void main() {
        vec3 paper = vec3(0.937, 0.902, 0.824), ink = vec3(0.169, 0.137, 0.11), ox = vec3(0.608, 0.227, 0.18);
        vec3 n = normalize(vN);
        float lit = clamp(dot(n, normalize(vec3(-0.4, 0.7, 0.6))) * 0.7 + 0.45, 0.0, 1.0);
        float rim = 1.0 - clamp(dot(n, normalize(vV)), 0.0, 1.0);
        // engraver's hatching: diagonal screen-space lines, denser where it's darker
        float h = fract((gl_FragCoord.x * 0.45 + gl_FragCoord.y * 0.9) / (3.2 * uRes));
        float dark = 1.0 - lit;
        float hatch = step(h, dark * 0.55);
        float cross = step(fract((gl_FragCoord.x * 0.9 - gl_FragCoord.y * 0.45) / (3.2 * uRes)), max(dark - 0.55, 0.0) * 0.9);
        float c = vC;
        if (uKind > 0.5) c = 0.5 + 0.5 * sin(vL.y * 130.0 + sin(vL.z * 9.0) * 1.5);       // cerebellum folia
        if (uKind > 1.5) c = 0.9;                                                         // brainstem: plain
        float crease = (1.0 - smoothstep(0.025, 0.075, c)) * 0.85;
        float outline = smoothstep(0.72, 0.9, rim);
        float a = clamp(max(max(hatch * 0.7, cross * 0.8), max(crease, outline)), 0.0, 1.0);
        vec3 col = mix(paper, ink, a * 0.92);
        // the scan plane: an oxblood line where it cuts the surface, a faint wash just below it
        float d = vL.y - uPlane;
        float cut = 1.0 - smoothstep(0.004, 0.012, abs(d));
        float dd = d * uDir;                                        // >0 on the side already scanned
        float wash = (dd > 0.0 && dd < 0.12) ? (1.0 - dd / 0.12) * 0.22 : 0.0;
        col = mix(col, ox, max(cut, wash * (0.4 + crease)));
        gl_FragColor = vec4(col, 1.0);
      }`,
  });
}

function fmt(iso) { const t = new Date(iso + 'T00:00:00Z'); return `${String(t.getUTCDate()).padStart(2, '0')} ${MON[t.getUTCMonth()]} ${t.getUTCFullYear()}`; }

async function init(root, data) {
  const S = {};
  const wrap = document.createElement('div');
  wrap.className = 'wrap fadein';
  root.appendChild(wrap);
  S.wrap = wrap;
  wrap.style.setProperty('--h', data.h + 'px');
  wrap.insertAdjacentHTML('beforeend', `<div class="cap">${data.cap}</div><div class="note">drawing, not his scan · drag to turn</div>
    <div class="scan"><span class="lab"></span><span class="dots"></span></div>`);
  S.lab = wrap.querySelector('.lab'); S.dots = wrap.querySelector('.dots');
  S.dots.innerHTML = data.scans.map(s => `<i class="${s.r ? 'r' : ''}"></i>`).join('');
  const load = loading(wrap, 'engraving the brain');
  const fail = msg => { load.remove(); wrap.insertAdjacentHTML('beforeend', `<div class="msg">${msg} Switch back to the engraving.</div>`); return S; };
  let THREE;
  try { THREE = await import(THREE_URL); } catch (e) { return fail('The 3D view could not load here.'); }
  await nextFrame();                                  // let the loading note paint before the heavy part
  let renderer;
  try { renderer = makeRenderer(THREE); } catch (e) { return fail('This browser has no 3D (WebGL).'); }
  wrap.prepend(renderer.domElement);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 50);
  camera.position.set(0, 0.3, 4.3);
  camera.lookAt(0, -0.16, 0);
  const brain = new THREE.Group();
  scene.add(brain);
  const mats = [];
  for (const side of [1, -1]) { const m = engraving(THREE, 0); mats.push(m); brain.add(new THREE.Mesh(hemisphere(THREE, side), m)); }
  const cb = new THREE.SphereGeometry(1, PHONE ? 80 : 120, PHONE ? 54 : 80);
  cb.scale(0.5, 0.26, 0.32); cb.translate(0, -0.5, -0.66);
  cb.setAttribute('crease', new THREE.BufferAttribute(new Float32Array(cb.attributes.position.count).fill(0.5), 1));
  const mc = engraving(THREE, 1); mats.push(mc); brain.add(new THREE.Mesh(cb, mc));
  const stem = new THREE.CylinderGeometry(0.13, 0.1, 0.75, 40, 8);
  stem.rotateX(-0.35); stem.translate(0, -0.78, -0.28);
  stem.setAttribute('crease', new THREE.BufferAttribute(new Float32Array(stem.attributes.position.count).fill(0.9), 1));
  const ms = engraving(THREE, 2); mats.push(ms); brain.add(new THREE.Mesh(stem, ms));
  // the scan plane itself: a faint sheet with a dashed oxblood frame
  const plane = new THREE.Group();
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(2.9, 2.6), new THREE.MeshBasicMaterial({ color: 0x9B3A2E, transparent: true, opacity: 0.07, side: THREE.DoubleSide, depthWrite: false }));
  sheet.rotateX(-Math.PI / 2);
  const fr = new THREE.BufferGeometry().setFromPoints([[-1.45, -1.3], [1.45, -1.3], [1.45, 1.3], [-1.45, 1.3], [-1.45, -1.3]].map(([x, z]) => new THREE.Vector3(x, 0, z)));
  const frame = new THREE.Line(fr, new THREE.LineDashedMaterial({ color: 0x9B3A2E, dashSize: 0.07, gapSize: 0.045, transparent: true, opacity: 0.8 }));
  frame.computeLineDistances();
  plane.add(sheet, frame);
  brain.add(plane);
  brain.rotation.set(0.12, -0.9, 0);
  Object.assign(S, { THREE, renderer, scene, camera, brain, mats, plane, yaw: -0.9, pitch: 0.12, t0: performance.now(), visible: true, data, load });
  // drag to turn (sideways drags only, so the page still scrolls on a phone)
  let drag = null;
  wrap.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY, yaw: S.yaw, pitch: S.pitch }; wrap.classList.add('drag'); S.idle = performance.now(); });
  window.addEventListener('pointermove', e => { if (!drag) return; S.yaw = drag.yaw + (e.clientX - drag.x) * 0.008; S.pitch = Math.max(-0.5, Math.min(0.6, drag.pitch + (e.clientY - drag.y) * 0.005)); });
  window.addEventListener('pointerup', () => { drag = null; wrap.classList.remove('drag'); S.idle = performance.now(); });
  const resize = () => { const w = wrap.clientWidth, h = wrap.clientHeight; if (!w || !h) return; renderer.setSize(w, h, false); camera.aspect = w / h;
    camera.fov = w < 520 ? 42 : 31; camera.updateProjectionMatrix(); for (const m of mats) m.uniforms.uRes.value = renderer.getPixelRatio(); };
  new ResizeObserver(resize).observe(wrap); resize();
  new IntersectionObserver(es => { S.visible = es[0].isIntersecting; }).observe(wrap);
  const PASS = 4600, MOVE = 0.84, TOP = 0.66, BOT = -0.62;   // each pass: move, then rest a moment
  const frameFn = now => {
    requestAnimationFrame(frameFn);
    if (!S.visible || !wrap.isConnected) return;
    const still = reduced();
    const t = still ? 0.42 * PASS : Math.max(0, now - S.t0);   // a frame can start just before t0
    const k = Math.floor(t / PASS), f = Math.min(1, (t % PASS) / (PASS * MOVE));
    const e = f < .5 ? 4 * f * f * f : 1 - Math.pow(-2 * f + 2, 3) / 2;
    const down = k % 2 === 0;                          // down on one scan, back up on the next: no jump
    const y = down ? TOP + (BOT - TOP) * e : BOT + (TOP - BOT) * e;
    plane.position.y = y;
    for (const m of mats) { m.uniforms.uPlane.value = y; m.uniforms.uDir.value = down ? 1 : -1; }
    const sc = S.data.scans, i = still ? sc.length - 1 : k % sc.length;
    if (S.cur !== i) {
      S.cur = i;
      S.lab.classList.remove('swap'); void S.lab.offsetWidth; S.lab.classList.add('swap');
      S.lab.innerHTML = `Scan <b>${i + 1}</b> of ${sc.length} · ${fmt(sc[i].date)}${sc[i].r ? ' · rougher scan' : ''}`;
      S.dots.querySelectorAll('i').forEach((d, j) => d.classList.toggle('on', j === i));
    }
    if (!drag && !still && now - (S.idle || 0) > 1800) S.yaw += 0.0022;
    brain.rotation.set(S.pitch, S.yaw, 0);
    renderer.render(scene, camera);
    if (S.load) { S.load.classList.add('done'); setTimeout(() => S.load && S.load.remove(), 500); S.load = null; }
  };
  requestAnimationFrame(frameFn);
  return S;
}

export default function (component) {
  const { data, parentElement } = component;
  if (!data) return;
  if (parentElement.__brain) { parentElement.__brain.then(S => { if (S) { S.data = data; S.wrap.style.setProperty('--h', data.h + 'px'); } }); return; }
  parentElement.__brain = init(parentElement, data);
}
""".replace("__THREE__", THREE)

# ---------------------------------------------------------------------------------------------
TREND_CSS = COMMON_CSS + """
.wrap { background: radial-gradient(ellipse at 50% 35%, #FFFDF9 0%, #F6F0E3 100%);
  font-family: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif; }
.lbl { position: absolute; left: 0; top: 0; white-space: nowrap; pointer-events: none; font-size: 11px; color: #6B5E52;
  transform: translate(-50%, -50%); will-change: transform; }
.lbl.lane { font-size: 12px; font-weight: 600; color: #2B231C; transform: translate(-100%, -50%); padding-right: 6px; }
.lbl.lane.main { color: #9B3A2E; }
.lbl.slope { font-size: 12.5px; font-weight: 650; transform: translate(0, -50%); padding-left: 8px; }
.lbl.tick { color: #A49B8F; }
.tip { position: absolute; pointer-events: none; background: #FFFDF9; border: 1px solid #E4DCCB; border-radius: 10px;
  padding: .4rem .55rem; font-size: 12px; line-height: 1.4; color: #2B231C; box-shadow: 0 6px 18px rgba(43,35,28,.12);
  opacity: 0; transition: opacity .12s; white-space: nowrap; z-index: 2; }
.tip.on { opacity: 1; }
.hint { font-family: Inter, -apple-system, sans-serif; font-style: normal; }
"""

TREND_JS = r"""
const THREE_URL = '__THREE__';
const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const reduced = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
// Phones and tablets get lighter geometry and a lower pixel ratio, so the view is quick to draw.
const PHONE = (window.matchMedia && window.matchMedia('(pointer: coarse)').matches) || window.innerWidth < 700;
const nextFrame = () => new Promise(r => requestAnimationFrame(() => r()));
function loading(wrap, words) {
  const el = document.createElement('div'); el.className = 'load';
  el.innerHTML = `<span>${words}</span><i></i><i></i><i></i>`; wrap.appendChild(el); return el;
}
function makeRenderer(THREE) {
  const dpr = Math.min(window.devicePixelRatio || 1, PHONE ? 1.5 : 2);
  const r = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: PHONE ? 'low-power' : 'default' });
  r.setPixelRatio(dpr); return r;
}
const W = 4.4, HGT = 1.6, GAP = 1.05;
const BG = 0xF6F0E3;
const ease = f => f < .5 ? 4 * f * f * f : 1 - Math.pow(-2 * f + 2, 3) / 2;
const clamp01 = x => Math.max(0, Math.min(1, x));
const INTRO = { grow: 380, spreadFrom: 260, spread: 900 };   // ms: dots rise, then the lanes fan out of the main one
const hex = c => parseInt(c.slice(1), 16);
function dayDate(s, d) { const t = new Date(s + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() + Math.round(d)); return t; }
function fmtDay(s, d) { const t = dayDate(s, d); return `${String(t.getUTCDate()).padStart(2, '0')} ${MON[t.getUTCMonth()]} ${t.getUTCFullYear()}`; }

async function init(root) {
  const S = { labels: [], pick: [] };
  const wrap = document.createElement('div');
  wrap.className = 'wrap fadein';
  root.appendChild(wrap);
  S.wrap = wrap;
  S.tip = document.createElement('div'); S.tip.className = 'tip'; wrap.appendChild(S.tip);
  S.hint = document.createElement('div'); S.hint.className = 'hint'; S.hint.textContent = 'drag to turn'; wrap.appendChild(S.hint);
  S.load = loading(wrap, 'building the 3D view');
  const fail = msg => { S.load.remove(); wrap.insertAdjacentHTML('beforeend', `<div class="msg">${msg} Switch back to Basic.</div>`); return S; };
  let THREE;
  try { THREE = await import(THREE_URL); } catch (e) { return fail('The 3D view could not load here.'); }
  let renderer;
  try { renderer = makeRenderer(THREE); } catch (e) { return fail('This browser has no 3D (WebGL).'); }
  wrap.prepend(renderer.domElement);
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0xE4DCCB, 2.0));
  const sun = new THREE.DirectionalLight(0xffffff, 1.3); sun.position.set(-2, 4, 3); scene.add(sun);
  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 60);
  const world = new THREE.Group(); scene.add(world);
  Object.assign(S, { THREE, renderer, scene, camera, world, yaw: -0.62, pitch: 0.5, dist: 7.8, t0: performance.now(), visible: true });
  let drag = null;
  wrap.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY, yaw: S.yaw, pitch: S.pitch }; wrap.classList.add('drag'); S.idle = performance.now(); });
  window.addEventListener('pointermove', e => {
    if (drag) { S.moved = true; S.yaw = Math.max(-1.5, Math.min(1.0, drag.yaw + (e.clientX - drag.x) * 0.005)); S.pitch = Math.max(0.02, Math.min(1.1, drag.pitch + (e.clientY - drag.y) * 0.005)); return; }
    hover(S, e);
  });
  window.addEventListener('pointerup', () => { if (!drag) return; drag = null; wrap.classList.remove('drag'); S.idle = performance.now();
    S.base = S.yaw - Math.sin((S.idle + 2500 - S.t0) / 4200) * 0.28; });   // the sway picks up from where it was left
  wrap.addEventListener('pointerleave', () => S.tip.classList.remove('on'));
  const resize = () => { const w = wrap.clientWidth, h = wrap.clientHeight; if (!w || !h) return; renderer.setSize(w, h, false); camera.aspect = w / h;
    const asp = w / h; S.narrow = asp < 1.2; S.dist = asp >= 1.8 ? 8.2 : 8.2 * Math.pow(1.8 / asp, 0.85); /* narrow screens step back */
    if (S.narrow && !S.moved) S.pitch = 0.95; camera.updateProjectionMatrix(); };
  new ResizeObserver(resize).observe(wrap); resize();
  new IntersectionObserver(es => { S.visible = es[0].isIntersecting; }).observe(wrap);
  const frameFn = now => {
    requestAnimationFrame(frameFn);
    if (!S.visible || !wrap.isConnected || !S.data) return;
    const still = reduced();
    if (!drag && !still && now - (S.idle || 0) > 2500) S.yaw = S.base + Math.sin((now - S.t0) / 4200) * 0.28;   // a slow parallax sway
    const cx = Math.sin(S.yaw) * Math.cos(S.pitch) * S.dist, cy = Math.sin(S.pitch) * S.dist, cz = Math.cos(S.yaw) * Math.cos(S.pitch) * S.dist;
    camera.position.set(cx, cy + 0.5, cz); if (S.narrow) camera.lookAt(-0.1, 0.3, 0.2); else camera.lookAt(0.3, 0.12, 0.2);
    if (S.introAt != null) {                                   // the opening: rise, then fan out
      const t = (now - S.introAt);
      const g = 1 - Math.pow(1 - clamp01(t / INTRO.grow), 3);
      const sp = ease(clamp01((t - INTRO.spreadFrom) / INTRO.spread));
      apply(S, g, sp);
      if (t > INTRO.spreadFrom + INTRO.spread) { S.introAt = null; apply(S, 1, 1, true); }
    }
    renderer.render(scene, camera);
    placeLabels(S);
    if (S.load) { S.load.classList.add('done'); const l = S.load; setTimeout(() => l.remove(), 500); S.load = null; }
  };
  S.base = S.yaw;
  requestAnimationFrame(frameFn);
  return S;
}

function clear(S) {
  const { world } = S;
  while (world.children.length) { const c = world.children.pop(); c.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); }); }
  for (const l of S.labels) l.el.remove();
  S.labels = []; S.pick = []; S.lanes = [];
}

// A label keeps its final place (fin); y0, when set, is where it starts during the opening.
function label(S, cls, html, fin, y0 = null, fades = false) {
  const el = document.createElement('div'); el.className = 'lbl ' + cls; el.innerHTML = html;
  S.wrap.appendChild(el);
  const L = { el, fin, y0, fades, pos: fin.clone() }; S.labels.push(L); return L;
}

const mix = (c, k) => { const a = new Uint8Array([c >> 16, (c >> 8) & 255, c & 255]), bg = [BG >> 16, (BG >> 8) & 255, BG & 255];
  return ((a[0] + (bg[0] - a[0]) * k) << 16) | ((a[1] + (bg[1] - a[1]) * k) << 8) | (a[2] + (bg[2] - a[2]) * k); };

function build(S, D, intro) {
  const { THREE, world } = S;
  clear(S);
  const X = d => -W / 2 + (d - D.x0) / ((D.x1 - D.x0) || 1) * W;
  const Y = v => v / (D.ytop || 1) * HGT;
  const n = D.lanes.length, Z = i => (i - (n - 1) / 2) * GAP;
  const mi = Math.max(0, D.lanes.findIndex(L => L.main));
  S.zc = Z(mi);
  const M = D.lanes[mi], mainAt = new Map(M.pts.map(p => [p.d, p.v]));
  const mainLine = d => { if (!M.line) return null; const [[d0, v0], [d1, v1]] = M.line; return v0 + (v1 - v0) * (d - d0) / ((d1 - d0) || 1); };
  // the axis: year lines across all lanes and lines on the back wall, in one group that folds flat
  const ax = [];
  const s0 = dayDate(D.surgery, D.x0).getUTCFullYear(), s1 = dayDate(D.surgery, D.x1).getUTCFullYear();
  for (let yr = s0; yr <= s1 + 1; yr++) for (const m of [0, 6]) {
    const d = (Date.UTC(yr, m, 1) - Date.parse(D.surgery + 'T00:00:00Z')) / 864e5;
    if (d < D.x0 || d > D.x1) continue;
    ax.push(X(d), 0, Z(0) - 0.3, X(d), 0, Z(n - 1) + 0.3);
    label(S, 'tick', `${MON[m]} ${yr}`, new THREE.Vector3(X(d), -0.12, Z(n - 1) + 0.45));
  }
  for (let k = 0; k <= 4; k++) {
    const v = D.ytop * k / 4;
    ax.push(-W / 2, Y(v), Z(0) - 0.3, W / 2, Y(v), Z(0) - 0.3);
    label(S, 'tick', v.toFixed(v < 10 ? 1 : 0), new THREE.Vector3(-W / 2 - 0.18, Y(v), Z(0) - 0.3));
  }
  label(S, 'tick', D.unit, new THREE.Vector3(-W / 2 - 0.2, Y(D.ytop) + 0.2, Z(0) - 0.3));
  const axg = new THREE.BufferGeometry(); axg.setAttribute('position', new THREE.Float32BufferAttribute(ax, 3));
  S.axis = new THREE.LineSegments(axg, new THREE.LineBasicMaterial({ color: 0xDDD3C1 }));
  world.add(S.axis);
  const sph = new THREE.SphereGeometry(1, PHONE ? 12 : 18, PHONE ? 9 : 12);
  const rod = new THREE.CylinderGeometry(1, 1, 1, PHONE ? 8 : 12, 1); rod.rotateZ(-Math.PI / 2);   // along x, length 1
  D.lanes.forEach((L, i) => {
    const lane = { z: Z(i), pts: L.pts, name: L.name };
    // a faint glass card behind each lane
    lane.card = new THREE.Mesh(new THREE.PlaneGeometry(W + 0.3, HGT + 0.25),
      new THREE.MeshBasicMaterial({ color: hex(L.main ? '#9B3A2E' : '#2F4868'), transparent: true, opacity: L.main ? 0.06 : 0.035, side: THREE.DoubleSide, depthWrite: false }));
    world.add(lane.card);
    // all of a lane's dots in one draw call; dots left out of the trend are paler
    const inst = new THREE.InstancedMesh(sph, new THREE.MeshLambertMaterial({ color: 0xffffff }), Math.max(1, L.pts.length));
    inst.count = L.pts.length;
    const col = new THREE.Color();
    lane.dots = L.pts.map((p, j) => { const made = p.s === 'what-if';            // the made-up scan stands out, as in Basic
      inst.setColorAt(j, col.setHex(p.used || made ? hex(p.c) : mix(hex(p.c), 0.45)));
      return { x: X(p.d), y0: Y(mainAt.has(p.d) ? mainAt.get(p.d) : p.v), y1: Y(p.v), r: made ? 0.085 : p.used ? 0.055 : 0.04 }; });
    if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
    inst.userData = lane; world.add(inst); S.pick.push(inst); lane.inst = inst;
    // stems to the floor and the lane's floor rule, also one draw call
    const sp = new Float32Array((L.pts.length + 1) * 6), sc = new Float32Array((L.pts.length + 1) * 6);
    L.pts.forEach((p, j) => { col.setHex(mix(hex(p.c), p.used ? 0.65 : 0.85)); for (const o of [0, 3]) sc.set([col.r, col.g, col.b], j * 6 + o); });
    col.setHex(0xD8CDB9); for (const o of [0, 3]) sc.set([col.r, col.g, col.b], L.pts.length * 6 + o);
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); sg.setAttribute('color', new THREE.BufferAttribute(sc, 3));
    lane.stems = new THREE.LineSegments(sg, new THREE.LineBasicMaterial({ vertexColors: true }));
    lane.stems.frustumCulled = false; world.add(lane.stems);
    if (L.line) {
      const [[d0, v0], [d1, v1]] = L.line;
      const m0 = mainLine(d0), m1 = mainLine(d1);
      lane.line = { xa: X(d0), xb: X(d1), ya1: Y(v0), yb1: Y(v1), ya0: Y(m0 ?? v0), yb0: Y(m1 ?? v1) };
      lane.tube = new THREE.Mesh(rod, new THREE.MeshLambertMaterial({ color: hex(L.trend), emissive: hex(L.trend), emissiveIntensity: .12 }));
      lane.tube.userData.r = L.main ? 0.028 : 0.018;
      world.add(lane.tube);
      label(S, 'slope', `<span style="color:${L.trend}">${L.slope}</span>`, new THREE.Vector3(X(d1), Y(v1), Z(i)), lane.line.yb0, true);
    }
    label(S, 'lane' + (L.main ? ' main' : ''), S.narrow && L.short ? L.short : L.name, new THREE.Vector3(-W / 2 - 0.05, 0.08, Z(i)), null, true);
    S.lanes.push(lane);
  });
  if (intro && !reduced()) { S.introAt = performance.now(); apply(S, 0, 0); }
  else { S.introAt = null; apply(S, 1, 1, true); }
}

// Put everything in place for a moment of the opening: g = how far the dots have risen (0..1),
// s = how far the lanes have fanned out of the main one and taken their own values (0..1).
function apply(S, g, s, done = false) {
  const { THREE } = S, zc = S.zc, m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), sc = new THREE.Vector3();
  const Zs = z => zc + (z - zc) * s;
  S.axis.position.z = zc * (1 - s); S.axis.scale.z = Math.max(s, 0.002);
  for (const L of S.lanes) {
    const z = Zs(L.z);
    L.card.position.set(0, HGT / 2, z - 0.02);
    L.card.material.opacity = (L.card.material.userData.o ??= L.card.material.opacity) * s;
    const pos = L.stems.geometry.attributes.position.array;
    L.dots.forEach((d, j) => {
      const y = (d.y0 + (d.y1 - d.y0) * s) * g;
      L.inst.setMatrixAt(j, m4.compose(v.set(d.x, y, z), q.identity(), sc.setScalar(Math.max(0.001, d.r * g))));
      pos.set([d.x, 0, z, d.x, y, z], j * 6);
    });
    pos.set([-W / 2, 0, z, W / 2, 0, z], L.dots.length * 6);
    L.inst.instanceMatrix.needsUpdate = true; L.stems.geometry.attributes.position.needsUpdate = true;
    if (done) { L.inst.computeBoundingSphere(); L.inst.computeBoundingBox && L.inst.computeBoundingBox(); }
    if (L.tube) {
      const l = L.line, ya = (l.ya0 + (l.ya1 - l.ya0) * s) * g, yb = (l.yb0 + (l.yb1 - l.yb0) * s) * g;
      const dx = l.xb - l.xa, dy = yb - ya, len = Math.hypot(dx, dy) || 0.001, r = L.tube.userData.r;
      L.tube.position.set((l.xa + l.xb) / 2, (ya + yb) / 2, z);
      L.tube.rotation.set(0, 0, Math.atan2(dy, dx));
      L.tube.scale.set(len, r, r);
    }
  }
  for (const L of S.labels) {
    L.pos.set(L.fin.x, L.y0 == null ? L.fin.y : (L.y0 + (L.fin.y - L.y0) * s) * g, Zs(L.fin.z));
    L.el.style.opacity = L.fades ? clamp01(s * 1.4 - 0.2) : clamp01(g);
  }
}

function placeLabels(S) {
  const w = S.wrap.clientWidth, h = S.wrap.clientHeight, v = new S.THREE.Vector3();
  for (const L of S.labels) {
    v.copy(L.pos).project(S.camera);
    const x = (v.x + 1) / 2 * w, y = (1 - v.y) / 2 * h;
    L.el.style.translate = `${x.toFixed(1)}px ${y.toFixed(1)}px`;
    L.el.style.visibility = v.z < 1 ? 'visible' : 'hidden';
  }
}

function hover(S, e) {
  if (!S.THREE || !S.data || S.introAt != null) return;
  const r = S.wrap.getBoundingClientRect();
  if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) return;
  const ray = new S.THREE.Raycaster(), m = new S.THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(m, S.camera);
  const hit = ray.intersectObjects(S.pick, false)[0];
  if (!hit || hit.instanceId == null) { S.tip.classList.remove('on'); return; }
  const lane = hit.object.userData, p = lane.pts[hit.instanceId], D = S.data;
  S.tip.innerHTML = `<b>${fmtDay(D.surgery, p.d)}</b> · ${p.v.toFixed(D.nd)} ${D.unit === 'mL' ? 'mL' : ''}<div style="color:#6B5E52">${lane.name} · ${p.s}</div>`;
  let x = e.clientX - r.left + 14, y = e.clientY - r.top - 12;
  if (x + S.tip.offsetWidth > r.width) x = e.clientX - r.left - S.tip.offsetWidth - 10;
  S.tip.style.left = x + 'px'; S.tip.style.top = Math.max(0, y - S.tip.offsetHeight / 2) + 'px';
  S.tip.classList.add('on');
}

export default function (component) {
  const { data, parentElement } = component;
  if (!data) return;
  if (!parentElement.__trend3d) parentElement.__trend3d = init(parentElement);
  parentElement.__trend3d.then(S => {
    if (!S) return;
    S.wrap.style.setProperty('--h', data.h + 'px');
    const key = JSON.stringify(data);
    if (key === S.key || !S.THREE) { S.data = data; return; }
    const first = !S.key; S.key = key; S.data = data; build(S, data, first);   // the opening plays once, when 3D is switched on
  });
}
""".replace("__THREE__", THREE)

_brain = st.components.v2.component("otb_brain3d", html="", css=BRAIN_CSS, js=BRAIN_JS)
_trend = st.components.v2.component("otb_trend3d", html="", css=TREND_CSS, js=TREND_JS)


def brain3d(data: dict[str, Any], *, key: str, height: int) -> Any:
    """The turning, scanning brain. data: cap (caption), scans ([{date, r}]), h (height)."""
    return _brain(key=key, data={**data, "h": height}, height=height)


def trend3d(data: dict[str, Any], *, key: str, height: int) -> Any:
    """The trend in depth. data: lanes, x0, x1, ytop, unit, nd, surgery."""
    return _trend(key=key, data={**data, "h": height}, height=height)
