"""Draw the README plates in the 'Anatomical Atlas' style (docs/STYLE.md).

Engraving-style line art on parchment: ink outlines, hatching for shadow, lettered
callouts. Flat colours only, no gradients. Plates I and II are illustrations. Plate III
is drawn from the derived table in results/ (no patient image).

Run:  python assets/src/make_art.py   (writes assets/*.svg, deterministic)
"""
from __future__ import annotations

import math
import random
import re
from pathlib import Path

import numpy as np
from matplotlib.path import Path as MPath

OUT = Path(__file__).resolve().parents[1]

# --- palette (docs/STYLE.md): one meaning per colour ---------------------------------
PAPER, PAPER_DK = "#EFE6D2", "#E3D5B8"
INK, INK_SOFT, RULE = "#2B231C", "#5E5044", "#B8A684"
OXBLOOD = "#9B3A2E"     # FLAIR swelling volume
INDIGO = "#2F4868"      # ADC tissue density
OCHRE = "#B5852A"       # lower-quality scan
VERDIGRIS = "#4C7A5C"   # control passed
PLUM = "#6E3F66"        # control failed

SERIF = "'IM Fell English', 'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, serif"
FOOTER = "Research prototype. Not medical advice. · Data: Dan S. / openastrocytoma.com"


# --- small geometry helpers ------------------------------------------------------------
def cubic_points(d: str, steps: int = 24) -> list[tuple[float, float]]:
    """Sample an 'M x y C ... [Z]' path made only of absolute cubic segments."""
    toks = re.findall(r"[MCZ]|-?\d*\.?\d+", d)
    pts, i, cur = [], 0, (0.0, 0.0)
    while i < len(toks):
        t = toks[i]
        if t == "M":
            cur = (float(toks[i + 1]), float(toks[i + 2])); pts.append(cur); i += 3
        elif t == "C":
            i += 1
            while i + 5 < len(toks) + 1 and i < len(toks) and toks[i] not in "MCZ":
                p1 = (float(toks[i]), float(toks[i + 1])); p2 = (float(toks[i + 2]), float(toks[i + 3]))
                p3 = (float(toks[i + 4]), float(toks[i + 5])); i += 6
                for k in range(1, steps + 1):
                    u = k / steps
                    a, b, c, e = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
                    pts.append((a * cur[0] + b * p1[0] + c * p2[0] + e * p3[0],
                                a * cur[1] + b * p1[1] + c * p2[1] + e * p3[1]))
                cur = p3
        elif t == "Z":
            i += 1
        else:
            i += 1
    return pts


def smooth_path(pts: list[tuple[float, float]]) -> str:
    """Catmull-Rom through points, as cubic Beziers."""
    if len(pts) < 2:
        return ""
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    p = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d


def hatch_segments(inside, x0, y0, x1, y1, angle_deg, spacing, step=1.0):
    """Parallel hatch lines across a box, keeping only runs where inside(x, y) holds."""
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = math.hypot(x1 - x0, y1 - y0) / 2
    segs = []
    k = -half
    while k <= half:
        run = []
        t = -half
        while t <= half:
            x, y = cx + nx * k + dx * t, cy + ny * k + dy * t
            if x0 <= x <= x1 and y0 <= y <= y1 and inside(x, y):
                run.append((x, y))
            elif run:
                if len(run) > 2:
                    segs.append((run[0], run[-1]))
                run = []
            t += step
        if len(run) > 2:
            segs.append((run[0], run[-1]))
        k += spacing
    return segs


def seg_path(segs) -> str:
    return " ".join(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" for a, b in segs)


def ticks_along(pts, length=(2.5, 6.0), every=4.5, side=1, rng=None):
    """Short engraving ticks perpendicular to a polyline (the shaded wall of a sulcus)."""
    rng = rng or random.Random(0)
    out, acc = [], 0.0
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        if L == 0:
            continue
        acc += L
        if acc < every:
            continue
        acc = 0.0
        nx, ny = -(yb - ya) / L * side, (xb - xa) / L * side
        ln = rng.uniform(*length)
        out.append(((xb, yb), (xb + nx * ln, yb + ny * ln)))
    return out


# --- motion ----------------------------------------------------------------------------
# Intros are CSS keyframes, so prefers-reduced-motion can switch them off and static
# renderers show the finished drawing (every element's own attributes are its end state).
# Loops are SMIL with spline easing; each loop's first and last values match, so it never
# jumps. No gradients anywhere.
EASE_OUT = "cubic-bezier(.22,1,.36,1)"       # fast start, long soft landing
EASE_IN_OUT = "cubic-bezier(.65,0,.35,1)"
OVERSHOOT = "cubic-bezier(.34,1.56,.64,1)"   # small spring past the target, then back
SPL = "0.45 0 0.55 1"                         # SMIL ease-in-out for keySplines
SPL_OUT = "0.22 1 0.36 1"

STYLE = f"""<style>
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@keyframes ink{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
@keyframes pop{{0%{{opacity:0;transform:scale(.2)}}55%{{opacity:1}}100%{{opacity:1;transform:scale(1)}}}}
@keyframes grow{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
@keyframes thunk{{0%{{opacity:0;transform:scale(2.2) rotate(-14deg)}}62%{{opacity:1;transform:scale(.92) rotate(2deg)}}
  80%{{transform:scale(1.04) rotate(-1deg)}}100%{{opacity:1;transform:none}}}}
.d{{stroke-dasharray:1;animation:draw 1.2s {EASE_IN_OUT} both}}
.i{{animation:ink .9s {EASE_OUT} both}}
.r{{animation:rise 1s {EASE_OUT} both}}
.p{{animation:pop .75s {OVERSHOOT} both;transform-box:fill-box;transform-origin:center}}
.g{{animation:grow .8s {EASE_OUT} both;transform-box:fill-box;transform-origin:center}}
.t{{animation:thunk .55s ease-out both;transform-box:fill-box;transform-origin:center}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>"""


def at(delay: float, dur: float | None = None) -> str:
    """Inline timing for one element: animation-delay (and duration) in seconds."""
    s = f"animation-delay:{delay:.2f}s"
    if dur is not None:
        s += f";animation-duration:{dur:.2f}s"
    return f' style="{s}"'


# --- paper, frame, footer --------------------------------------------------------------
def paper(w: int, h: int, seed: int = 1) -> str:
    rng = random.Random(seed)
    parts = [f'<rect width="{w}" height="{h}" fill="{PAPER}"/>']
    for _ in range(3):  # foxing: soft irregular stains, flat colour
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(40, 110)
        pts = [(cx + r * (0.75 + 0.25 * rng.random()) * math.cos(t),
                cy + r * (0.75 + 0.25 * rng.random()) * math.sin(t))
               for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
        parts.append(f'<path d="{smooth_path(pts + pts[:3])}" fill="{PAPER_DK}" opacity="0.45"/>')
    specks = " ".join(f"M{rng.uniform(0, w):.0f} {rng.uniform(0, h):.0f}h0.01" for _ in range(int(w * h / 900)))
    parts.append(f'<path d="{specks}" stroke="{INK_SOFT}" stroke-width="1.3" stroke-linecap="round" opacity="0.22"/>')
    parts.append(f'<rect x="12" y="12" width="{w - 24}" height="{h - 24}" fill="none" stroke="{INK}" stroke-width="1.6"/>')
    parts.append(f'<rect x="18" y="18" width="{w - 36}" height="{h - 36}" fill="none" stroke="{INK}" stroke-width="0.6"/>')
    return "\n".join(parts)


def footer(w: int, h: int) -> str:
    return (f'<text x="{w - 34}" y="{h - 28}" text-anchor="end" font-family="{SERIF}" '
            f'font-size="12" font-style="italic" fill="{INK_SOFT}">{FOOTER}</text>')


def svg(w: int, h: int, body: str, label: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{label}">\n{STYLE}\n{body}\n</svg>\n')


def text(x, y, s, size=15, color=INK, italic=False, bold=False, anchor="start", extra="") -> str:
    st = ' font-style="italic"' if italic else ""
    wt = ' font-weight="700"' if bold else ""
    an = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x}" y="{y}" font-family="{SERIF}" font-size="{size}"{st}{wt}{an} '
            f'fill="{color}"{extra}>{s}</text>')


# --- the brain -------------------------------------------------------------------------
CEREBRUM = ("M30 190 C18 130 70 62 150 40 C220 20 330 14 395 42 C455 66 492 112 488 160 "
            "C486 188 470 204 446 209 C425 213 410 214 400 222 C414 240 410 266 386 279 "
            "C340 300 250 308 180 300 C130 294 90 282 62 266 C40 252 32 222 30 190 Z")
CEREBELLUM = ("M74 252 C58 292 104 342 176 344 C228 346 262 326 266 302 "
              "C236 300 150 296 74 252 Z")
BRAINSTEM = "M258 292 C268 322 270 352 262 384 C276 390 292 390 300 384 C298 352 306 322 322 292 Z"

MAJOR_SULCI = [
    "M401 222 C365 206 310 196 240 186 C222 183 210 176 203 164",   # lateral fissure
    "M252 22 C258 55 270 80 266 105 C262 128 280 150 288 186",       # central sulcus
    "M304 30 C312 60 318 88 312 112 C308 135 322 158 326 190",       # precentral
    "M206 34 C212 60 226 86 222 112 C218 135 226 150 222 168",       # postcentral
    "M318 70 C350 66 392 74 440 96",                                  # superior frontal
    "M322 128 C352 122 392 130 452 146",                              # inferior frontal
    "M385 250 C340 238 280 228 222 214 C196 208 178 196 168 180",    # superior temporal
    "M368 276 C320 274 262 268 200 258",                              # inferior temporal
    "M214 120 C186 112 150 112 112 128 C98 134 90 142 84 152",       # intraparietal
    "M92 78 C100 100 96 124 104 140",                                 # transverse occipital
    "M52 170 C62 186 64 210 58 232",                                  # lunate
    "M372 212 C368 202 364 192 360 182",                              # ascending ramus
    "M388 216 C392 208 398 200 404 192",                              # anterior ramus
]


def grow_folds(rng, inside, deep, major_pts):
    """Space-filling meanders. Each fold grows as a smoothly turning line and stops when it
    gets within SEP px of another line, which gives the labyrinth of gyri."""
    SEP, STEP = 11.5, 2.0
    W_, H_ = 520, 420
    occ = np.zeros((H_, W_), bool)
    yy, xx = np.mgrid[-8:9, -8:9]
    disk = (xx ** 2 + yy ** 2) <= (SEP / 2) ** 2

    def stamp(x, y):
        ix, iy = int(round(x)), int(round(y))
        if 8 <= ix < W_ - 8 and 8 <= iy < H_ - 8:
            occ[iy - 8:iy + 9, ix - 8:ix + 9] |= disk

    def free(x, y):
        ix, iy = int(round(x)), int(round(y))
        return 0 <= ix < W_ and 0 <= iy < H_ and not occ[iy, ix]

    for pts in major_pts:
        for x, y in cubic_points(smooth_path(pts), 12):
            stamp(x, y)

    def walk(x, y, th):
        trail, kap = [(x, y)], 0.0
        lag = int(SEP / STEP) + 2
        Lmax = rng.uniform(60, 190)
        while len(trail) * STEP < Lmax:
            kap = max(-0.14, min(0.14, kap + rng.gauss(0, 0.04)))
            th += kap
            nx_, ny_ = x + STEP * math.cos(th), y + STEP * math.sin(th)
            if not (free(nx_, ny_) and deep(nx_, ny_, 6)):
                break
            x, y = nx_, ny_
            trail.append((x, y))
            if len(trail) > lag:
                stamp(*trail[-lag])
        return trail

    seeds = [(gx + rng.uniform(-4, 4), gy + rng.uniform(-4, 4))
             for gx in np.arange(30, 495, 9.0) for gy in np.arange(20, 305, 9.0)]
    rng.shuffle(seeds)
    minor = []
    for sx, sy in seeds:
        if not (free(sx, sy) and deep(sx, sy, 8)):
            continue
        th = rng.uniform(0, 2 * math.pi)
        a = walk(sx, sy, th)
        b = walk(sx, sy, th + math.pi)
        line = b[::-1] + a[1:]
        for x, y in line:
            stamp(x, y)
        if len(line) * STEP >= 22:
            minor.append(line)
    return minor


def brain(seed: int = 7, t0: float = 0.0) -> tuple[str, str]:
    """Lateral view of a right hemisphere (front to the right), engraving style.

    Returns (drawing, cortex_id). The folds sit in a group with that id so a plate can
    reuse them, for example re-inked in oxblood inside a moving clip. Local coordinates
    span roughly x 18..495, y 14..392. The intro is an engraver's order: outline, then
    the big sulci, then the folds sweeping front to back, then shading.
    """
    rng = random.Random(seed)
    outline = cubic_points(CEREBRUM, 30)
    poly = MPath(outline)
    inside = lambda x, y: poly.contains_point((x, y))  # noqa: E731
    deep = lambda x, y, m: all(inside(x + m * math.cos(t), y + m * math.sin(t))  # noqa: E731
                               for t in np.linspace(0, 2 * math.pi, 8, endpoint=False))
    major_pts = [cubic_points(d, 20) for d in MAJOR_SULCI]

    parts = []
    # brainstem and cerebellum sit behind the cerebrum, so draw them first
    stem_poly = MPath(cubic_points(BRAINSTEM, 20))
    parts.append(f'<path d="{BRAINSTEM}" fill="{PAPER}"/>')
    stem_h = hatch_segments(lambda x, y: stem_poly.contains_point((x, y)) and x > 298 - (y - 292) * 0.02,
                            250, 290, 330, 392, 90, 3.2)
    parts.append(f'<path class="i" d="{seg_path(stem_h)}" stroke="{INK_SOFT}" stroke-width="0.6"{at(t0 + 1.6, 1.2)}/>')
    ridges = [((262, 310 + 9 * k), (318 - k, 308 + 9 * k)) for k in range(3)]
    parts.append(f'<path class="i" d="{seg_path(ridges)}" stroke="{INK}" stroke-width="0.9" fill="none"{at(t0 + 1.4)}/>')
    parts.append(f'<path class="d" pathLength="1" d="{BRAINSTEM}" fill="none" stroke="{INK}" stroke-width="1.8"{at(t0 + 0.5, 1.2)}/>')

    cb_poly = MPath(cubic_points(CEREBELLUM, 24))
    parts.append(f'<path d="{CEREBELLUM}" fill="{PAPER}"/>')
    folia = []
    for k in range(14):
        row = []
        for x in np.arange(60, 272, 2.0):
            y = 262 + 6.2 * k + 0.0016 * (x - 170) ** 2 - 0.06 * (x - 170)
            if cb_poly.contains_point((x, y)):
                row.append((float(x), float(y)))
            elif len(row) > 3:
                folia.append(row); row = []
        if len(row) > 3:
            folia.append(row)
    parts.append("".join(f'<path class="d" pathLength="1" d="{smooth_path(r[::3] + [r[-1]])}" fill="none" '
                         f'stroke="{INK}" stroke-width="0.8"{at(t0 + 1.0 + 0.05 * k, 0.8)}/>'
                         for k, r in enumerate(folia)))
    parts.append(f'<path class="d" pathLength="1" d="{CEREBELLUM}" fill="none" stroke="{INK}" stroke-width="1.8"{at(t0 + 0.3, 1.3)}/>')

    # cerebrum: paper fill, then shadow hatching along the underside
    parts.append(f'<path d="{CEREBRUM}" fill="{PAPER}"/>')
    shade = hatch_segments(lambda x, y: inside(x, y) and not inside(x - 8, y + 36), 10, 10, 500, 320, 58, 2.7)
    deep_shade = hatch_segments(lambda x, y: inside(x, y) and not inside(x - 4, y + 15), 10, 10, 500, 320, -40, 3.0)
    parts.append(f'<path class="i" d="{seg_path(shade)}" stroke="{INK_SOFT}" stroke-width="0.55"{at(t0 + 2.2, 1.4)}/>')
    parts.append(f'<path class="i" d="{seg_path(deep_shade)}" stroke="{INK_SOFT}" stroke-width="0.5"{at(t0 + 2.6, 1.4)}/>')

    minor = grow_folds(rng, inside, deep, major_pts)
    tick_rng = random.Random(seed + 1)
    ticks, cortex = [], []
    for line in minor:
        pts = line[::3] + ([line[-1]] if len(line) % 3 != 1 else [])
        xc = sum(p[0] for p in line) / len(line)
        delay = t0 + 1.1 + 1.5 * (495 - xc) / 470 + random.Random(int(xc * 10)).uniform(0, 0.25)
        cortex.append(f'<path class="d" pathLength="1" d="{smooth_path(pts)}" stroke-width="1.15"{at(delay, 0.9)}/>')
        ticks += ticks_along(line, (1.6, 4.2), 3.4, 1, tick_rng)
        ticks += ticks_along(line, (0.8, 2.0), 5.0, -1, tick_rng)
    for i, (d, pts) in enumerate(zip(MAJOR_SULCI, major_pts)):
        cortex.append(f'<path class="d" pathLength="1" d="{d}" stroke-width="1.8"{at(t0 + 0.6 + 0.07 * i, 1.0)}/>')
        ticks += ticks_along(pts, (2.5, 6.0), 4.0, 1, tick_rng)
        ticks += ticks_along(pts, (1.0, 2.5), 4.5, -1, tick_rng)
    parts.append(f'<g stroke="{INK}" fill="none" stroke-linecap="round"><g id="cortex">{"".join(cortex)}</g></g>')
    parts.append(f'<path class="i" d="{seg_path(ticks)}" stroke="{INK_SOFT}" stroke-width="0.55"{at(t0 + 2.8, 1.2)}/>')

    parts.append(f'<path class="d" pathLength="1" d="{CEREBRUM}" fill="none" stroke="{INK}" stroke-width="2.3" '
                 f'stroke-linejoin="round"{at(t0, 1.7)}/>')
    return "\n".join(parts), "cortex"


# --- plate I: banner -------------------------------------------------------------------
LABELS = [  # letter, point on the brain, label position (local coords)
    ("A", (420, 100), (502, 58)),
    ("B", (170, 72), (132, 8)),
    ("C", (52, 196), (-14, 160)),
    ("D", (300, 262), (356, 344)),
    ("E", (150, 326), (82, 380)),
    ("F", (284, 368), (336, 392)),
]
LEGEND = ["Frontal lobe", "Parietal lobe", "Occipital lobe", "Temporal lobe", "Cerebellum", "Brain stem"]
FLAGGED = {0, 3, 14, 18, 19}   # lower-quality scans, in date order (bundle README)
PASS_S = 4.0                    # one pass of the scan plane = one scan on the timeline
LOOP_START = 4.6                # loops begin once the intro has settled


def banner() -> str:
    W, H = 1280, 500
    ox, oy, sc = 70, 40, 0.98
    body = [paper(W, H, seed=3)]
    drawing, cortex = brain()
    g = [f'<g transform="translate({ox} {oy}) scale({sc})">', drawing]

    # the scan plane sweeps down and up; each pass lights the folds it crosses in oxblood
    # and moves the marker on the timeline to the next scan. Plane, lit band and marker
    # share one clock, so they stay in step forever.
    y_top, y_bot = 34, 300
    sweep = (f'values="{y_top};{y_bot};{y_top}" keyTimes="0;0.5;1" dur="{2 * PASS_S}s" begin="{LOOP_START}s" '
             f'repeatCount="indefinite" calcMode="spline" keySplines="{SPL};{SPL}"')
    g.append(f'<clipPath id="lit"><rect x="-10" y="{y_top - 9}" width="530" height="18">'
             f'<animate attributeName="y" {sweep.replace(f"{y_top};{y_bot};{y_top}", f"{y_top - 9};{y_bot - 9};{y_top - 9}")}/></rect></clipPath>')
    g.append(f'<use href="#{cortex}" fill="none" stroke="{OXBLOOD}" stroke-linecap="round" clip-path="url(#lit)"/>')
    g.append(f'<g transform="translate(0 {y_top})"><animateTransform attributeName="transform" type="translate" '
             f'{sweep.replace(f"{y_top};{y_bot};{y_top}", f"0 {y_top};0 {y_bot};0 {y_top}")}/>'
             f'<g class="i"{at(LOOP_START - 0.8)}>'
             f'<path d="M-6 0H510" stroke="{OXBLOOD}" stroke-width="1.2" stroke-dasharray="7 4"/>'
             f'<path d="M-6 -5v10M510 -5v10" stroke="{OXBLOOD}" stroke-width="1.2"/>'
             + text(514, 4, "axial slice", 12, OXBLOOD, italic=True) + '</g></g>')

    # the area the case is about: a dashed ring that breathes, no more precise than the reports
    g.append(f'<g class="p"{at(3.0)}><circle cx="394" cy="206" r="27" fill="none" stroke="{OXBLOOD}" stroke-width="2" '
             f'stroke-dasharray="5 4"><animate attributeName="r" values="27;30.5;27" keyTimes="0;0.5;1" dur="4.8s" '
             f'begin="{LOOP_START}s" repeatCount="indefinite" calcMode="spline" keySplines="{SPL};{SPL}"/>'
             f'<animate attributeName="stroke-dashoffset" values="0;-36" dur="9.6s" begin="{LOOP_START}s" repeatCount="indefinite"/></circle>'
             f'<path d="M388 206h12M394 200v12" stroke="{OXBLOOD}" stroke-width="1.6"/></g>')
    # leader lines draw out to the letters, then the letters land
    for i, (letter, (px, py), (lx, ly)) in enumerate(LABELS):
        g.append(f'<circle class="p" cx="{px}" cy="{py}" r="2.2" fill="{INK}"{at(3.1 + 0.11 * i)}/>'
                 f'<path class="d" pathLength="1" d="M{px} {py}L{lx + 8} {ly - 5}" stroke="{INK}" stroke-width="0.8"{at(3.15 + 0.11 * i, 0.55)}/>'
                 + text(lx, ly, letter, 19, INK, italic=True, extra=f' class="p"{at(3.55 + 0.11 * i)}'))
    g.append("</g>")
    body += g

    tx = 640
    body.append(text(tx, 86, "PLATE I · SUNDAI HACK 153", 14, INK_SOFT, extra=f' letter-spacing="3.5" class="r"{at(0.2)}'))
    body.append(text(tx - 3, 152, "open-tumor-board", 66, INK, bold=True, extra=f' class="r"{at(0.35, 1.2)}'))
    body.append(f'<path class="d" pathLength="1" d="M{tx + 270} 172H{tx}" stroke="{INK}" stroke-width="0.9"{at(0.8)}/>'
                f'<path class="d" pathLength="1" d="M{tx + 270} 172H{tx + 540}" stroke="{INK}" stroke-width="0.9"{at(0.8)}/>'
                f'<path class="p" d="M{tx + 270} 165l7 7-7 7-7-7z" fill="{OXBLOOD}"{at(0.7)}/>')
    for k, line in enumerate(["Dan's twenty brain scans came from different",
                              "machines over three years. We measured each one",
                              "the same way to see what really changed."]):
        body.append(text(tx, 210 + 30 * k, line, 23, INK, italic=True, extra=f' class="r"{at(1.0 + 0.14 * k)}'))
    for i, name in enumerate(LEGEND):
        x, y = tx + (i % 3) * 196, 318 + (i // 3) * 24
        body.append(text(x, y, f'<tspan font-style="italic">{"ABCDEF"[i]}.</tspan> {name}', 15, INK,
                         extra=f' class="r"{at(1.7 + 0.06 * i)}'))
    body.append(f'<g class="r"{at(2.1)}><circle cx="{tx + 6}" cy="362" r="6" fill="none" stroke="{OXBLOOD}" stroke-width="1.6" stroke-dasharray="3 2"/>'
                + text(tx + 20, 367, "roughly where the 2023 surgery was (drawing, not his scan)", 15) + "</g>")

    # the twenty scans, with a marker that steps along in time with the scan plane
    y = 420
    step = 24.5
    x_first = tx + 74
    body.append(text(tx, y + 5, "Dec 2023", 13, INK_SOFT, italic=True, extra=f' class="i"{at(2.2)}'))
    body.append(f'<path class="d" pathLength="1" d="M{tx + 62} {y}H{tx + 545}" stroke="{INK}" stroke-width="0.8"{at(2.2, 1.4)}/>')
    for i in range(20):
        cx = x_first + i * step
        if i in FLAGGED:
            dot = f'<circle cx="{cx:.1f}" cy="{y}" r="5.2" fill="{PAPER}" stroke="{OCHRE}" stroke-width="2"'
        else:
            dot = f'<circle cx="{cx:.1f}" cy="{y}" r="4.6" fill="{INK}"'
        body.append(dot + f' class="p"{at(2.35 + 0.065 * i)}/>')
    body.append(text(tx + 555, y + 5, "Nov 2026", 13, INK_SOFT, italic=True, extra=f' class="i"{at(3.6)}'))
    n = 20
    total = n * PASS_S
    vals, kts = [], []
    for i in range(n):                         # hold on scan i, then glide to the next
        vals += [f"{i * step:.1f} 0", f"{i * step:.1f} 0"]
        kts += [i * PASS_S / total, (i * PASS_S + PASS_S - 0.7) / total]
    vals.append("0 0"); kts.append(1.0)        # last glide runs back to the first scan
    body.append(f'<g class="i"{at(LOOP_START - 0.6)}><g><animateTransform attributeName="transform" type="translate" '
                f'values="{";".join(vals)}" keyTimes="{";".join(f"{k:.4f}" for k in kts)}" dur="{total:.0f}s" '
                f'begin="{LOOP_START}s" repeatCount="indefinite" calcMode="spline" keySplines="{";".join([SPL] * (len(vals) - 1))}"/>'
                f'<circle cx="{x_first}" cy="{y}" r="9.5" fill="none" stroke="{OXBLOOD}" stroke-width="1.6"/></g></g>')
    body.append(f'<g class="r"{at(3.3)}><circle cx="{tx + 6}" cy="{y + 26}" r="4.6" fill="{INK}"/>'
                + text(tx + 16, y + 30, "one scan", 13, INK_SOFT)
                + f'<circle cx="{tx + 96}" cy="{y + 26}" r="5.2" fill="{PAPER}" stroke="{OCHRE}" stroke-width="2"/>'
                + text(tx + 108, y + 30, "older machine or odd settings, read with care", 13, INK_SOFT) + "</g>")
    body.append(text(34, H - 28, "Fig. 1. Right side of the brain, front to the right. Engraving after the atlases; illustration only.",
                     12, INK_SOFT, italic=True))
    body.append(footer(W, H))
    return svg(W, H, "\n".join(body),
               "Plate I: an engraved drawing of the right side of a brain with lettered lobes, a dashed circle "
               "near the front-temporal region, a scan plane sweeping through it, and twenty dots for twenty "
               "scans. Illustration, not patient data.")


# --- plate II: how it works ------------------------------------------------------------
def mini_axial(cx, cy, rx, ry, seed, color=INK) -> str:
    """A tiny top-down brain slice, engraved."""
    rng = random.Random(seed)
    out = [f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{PAPER}" stroke="{color}" stroke-width="1.2"/>',
           f'<path d="M{cx} {cy - ry + 3}V{cy + ry - 3}" stroke="{color}" stroke-width="0.8"/>']
    for side in (-1, 1):
        for k in range(5):
            yy = cy - ry * 0.65 + k * ry * 0.32
            x0 = cx + side * rx * 0.2
            w = rx * rng.uniform(0.35, 0.55)
            out.append(f'<path d="M{x0:.1f} {yy:.1f}q{side * w / 2:.1f} {-rng.uniform(2, 5):.1f} {side * w:.1f} {rng.uniform(-2, 2):.1f}" '
                       f'fill="none" stroke="{color}" stroke-width="0.7"/>')
    out.append(f'<path d="M{cx - rx * 0.22} {cy - 3}q{rx * 0.08} 6 0 10M{cx + rx * 0.22} {cy - 3}q{-rx * 0.08} 6 0 10" '
               f'fill="none" stroke="{color}" stroke-width="0.9"/>')
    return "".join(out)


def smil(attr: str, values: list, key_times: list[float], dur: float, begin: float = 0.0,
         transform: str | None = None, ease: str = SPL) -> str:
    """A seamless spline-eased SMIL loop. First and last values must match."""
    assert values[0] == values[-1], "loop would jump"
    tag = "animateTransform" if transform else "animate"
    ty = f' type="{transform}"' if transform else ""
    return (f'<{tag} attributeName="{attr}"{ty} values="{";".join(str(v) for v in values)}" '
            f'keyTimes="{";".join(f"{k:.3f}" for k in key_times)}" dur="{dur}s" begin="{begin}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines="{";".join([ease] * (len(values) - 1))}"/>')


def how_it_works() -> str:
    W, H = 1280, 420
    body = [paper(W, H, seed=11)]
    body.append(text(40, 62, "PLATE II · HOW IT WORKS", 14, INK_SOFT, extra=f' letter-spacing="3.5" class="r"{at(0.1)}'))
    xs = [40, 286, 532, 778, 1024]
    cw = 216
    caps = [("Fig. 2. Twenty scans", ["Three years of MRIs,", "three image types each."]),
            ("Fig. 3. One grid", ["Every scan lined up", "voxel for voxel (data lab)."]),
            ("Fig. 4. Measure", ["Same rule on every scan:", "swelling, and how dense."]),
            ("Fig. 5. Try to break it", ["The healthy side should", "read zero and stay flat."]),
            ("Fig. 6. The answer", ["A trend, and the smallest", "change worth believing."])]
    for i, x in enumerate(xs):
        d0 = 0.25 + 0.16 * i
        body.append(f'<rect class="d" pathLength="1" x="{x}" y="86" width="{cw}" height="270" fill="none" stroke="{INK}" '
                    f'stroke-width="0.8"{at(d0, 1.1)}/>')
        t, lines = caps[i]
        body.append(text(x + 14, 302, t, 18, INK, bold=True, extra=f' class="r"{at(d0 + 0.5)}'))
        for k, ln in enumerate(lines):
            body.append(text(x + 14, 326 + 19 * k, ln, 15, INK_SOFT, italic=True, extra=f' class="r"{at(d0 + 0.6 + 0.08 * k)}'))

    # Fig 2: film sheets fan out from a stack, once
    cx, cy = xs[0] + 108, 180
    for k, ang in enumerate((-14, -5, 5)):
        body.append(f'<g transform="rotate({ang} {cx} {cy + 60})"><g>'
                    f'<animateTransform attributeName="transform" type="rotate" values="{-ang} {cx} {cy + 60};{-ang} {cx} {cy + 60};0 {cx} {cy + 60}" '
                    f'keyTimes="0;0.45;1" dur="1.6s" fill="freeze" calcMode="spline" keySplines="0 0 1 1;{SPL_OUT}"/>'
                    f'<rect x="{cx - 52}" y="{cy - 62}" width="104" height="124" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>'
                    f'<rect x="{cx - 46}" y="{cy - 56}" width="92" height="112" fill="none" stroke="{INK}" stroke-width="0.5"/>'
                    + (mini_axial(cx, cy, 30, 38, 20 + k) if k == 2 else "") + "</g></g>")
    body.append(text(cx + 40, cy + 74, "×20", 11, INK_SOFT, italic=True, extra=f' class="p"{at(1.5)}'))

    # Fig 3: a ghost scan drifts in and snaps onto the grid; the grid flashes when it lands
    cx, cy = xs[1] + 108, 176
    dur3 = 5.0
    body.append(f'<circle cx="{cx}" cy="{cy}" r="70" fill="none" stroke="{INK}" stroke-width="0.9"/>')
    marks = "".join(f'<path d="M{cx + 70 * math.cos(math.radians(a)):.1f} {cy + 70 * math.sin(math.radians(a)):.1f}'
                    f'L{cx + (78 if a % 30 == 0 else 74) * math.cos(math.radians(a)):.1f} {cy + (78 if a % 30 == 0 else 74) * math.sin(math.radians(a)):.1f}" '
                    f'stroke="{INK}" stroke-width="0.9"/>' for a in range(0, 360, 10))
    body.append(marks)
    body.append(mini_axial(cx, cy, 44, 54, 31))
    body.append(f'<g opacity="0">{smil("opacity", [0, 0, 0.75, 0.75, 0, 0], [0, 0.1, 0.2, 0.62, 0.72, 1], dur3, 1.2)}'
                f'<g>{smil("transform", ["18 -12", "18 -12", "0 0", "0 0", "18 -12"], [0, 0.18, 0.5, 0.75, 1], dur3, 1.2, "translate")}'
                f'<g>{smil("transform", [f"10 {cx} {cy}", f"10 {cx} {cy}", f"0 {cx} {cy}", f"0 {cx} {cy}", f"10 {cx} {cy}"], [0, 0.18, 0.5, 0.75, 1], dur3, 1.2, "rotate")}'
                f'<g opacity="0.85">{mini_axial(cx, cy, 44, 54, 31, INDIGO)}</g></g></g></g>')
    grid = "".join(f'<path d="M{cx - 54} {cy - 54 + k * 12}H{cx + 54}M{cx - 54 + k * 12} {cy - 54}V{cy + 54}" stroke="{INDIGO}" stroke-width="0.4"/>' for k in range(10))
    body.append(f'<g opacity="0.25">{grid}{smil("opacity", [0.25, 0.25, 0.8, 0.25, 0.25], [0, 0.48, 0.54, 0.7, 1], dur3, 1.2)}</g>')
    body.append(f'<path class="d" pathLength="1" d="M{cx - 82} {cy}H{cx + 82}" stroke="{OXBLOOD}" stroke-width="0.9"{at(0.9)}/>'
                f'<path class="d" pathLength="1" d="M{cx} {cy - 82}V{cy + 82}" stroke="{OXBLOOD}" stroke-width="0.9"{at(1.0)}/>')

    # Fig 4: dividers step across a hatched patch (oxblood = swelling, indigo = density)
    cx, cy = xs[2] + 108, 200
    blob = smooth_path([(cx - 70, cy + 20), (cx - 50, cy - 4), (cx - 18, cy + 2), (cx - 8, cy + 26), (cx - 40, cy + 44), (cx - 66, cy + 36), (cx - 70, cy + 20)])
    body.append(f'<clipPath id="b4"><path d="{blob}"/></clipPath><path d="{blob}" fill="{PAPER}" stroke="{OXBLOOD}" stroke-width="1.4"/>'
                f'<g clip-path="url(#b4)">' + "".join(f'<path class="d" pathLength="1" d="M{cx - 90 + k * 4} {cy - 20}l40 80" stroke="{OXBLOOD}" stroke-width="0.7"{at(0.9 + 0.025 * k, 0.6)}/>' for k in range(30)) + "</g>")
    blob2 = smooth_path([(cx + 14, cy + 30), (cx + 30, cy + 8), (cx + 60, cy + 12), (cx + 70, cy + 34), (cx + 44, cy + 50), (cx + 18, cy + 44), (cx + 14, cy + 30)])
    body.append(f'<clipPath id="b5"><path d="{blob2}"/></clipPath><path d="{blob2}" fill="{PAPER}" stroke="{INDIGO}" stroke-width="1.4"/>'
                f'<g clip-path="url(#b5)">' + "".join(f'<path class="d" pathLength="1" d="M{cx} {cy + k * 3.4}h90" stroke="{INDIGO}" stroke-width="0.7"{at(1.3 + 0.03 * k, 0.6)}/>' for k in range(18))
                + "".join(f'<path class="i" d="M{cx + k * 3.4} {cy}v70" stroke="{INDIGO}" stroke-width="0.5"{at(1.9 + 0.015 * k)}/>' for k in range(26)) + "</g>")
    piv = (cx - 2, cy - 92)
    p = f"{piv[0]} {piv[1]}"
    for sign, foot in ((-1, (cx - 62, cy + 18)), (1, (cx - 14, cy + 24))):
        body.append(f'<g>{smil("transform", [f"0 {p}", f"{4 * sign} {p}", f"{4 * sign} {p}", f"0 {p}", f"0 {p}"], [0, 0.3, 0.5, 0.8, 1], 4.2, 1.5, "rotate")}'
                    f'<path d="M{p}L{foot[0]} {foot[1]}" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>'
                    f'<path d="M{p}L{foot[0]} {foot[1]}" stroke="{PAPER}" stroke-width="1"/></g>')
    body.append(f'<circle cx="{piv[0]}" cy="{piv[1]}" r="7" fill="{PAPER}" stroke="{INK}" stroke-width="1.6"/><circle cx="{piv[0]}" cy="{piv[1]}" r="2" fill="{INK}"/>'
                f'<path d="M{piv[0]} {piv[1] - 7}v-12" stroke="{INK}" stroke-width="2"/>')
    body.append(text(cx + 14, cy - 40, "swelling", 12, OXBLOOD, italic=True, extra=f' class="r"{at(1.2)}')
                + text(cx + 14, cy - 24, "density", 12, INDIGO, italic=True, extra=f' class="r"{at(1.6)}'))

    # Fig 5: a balance, this side against the mirror side. A weight tips it, then it
    # rocks and settles like a real beam: each swing smaller than the last.
    cx, cy = xs[3] + 108, 150
    body.append(f'<path d="M{cx} {cy}V{cy + 110}M{cx - 34} {cy + 116}H{cx + 34}" stroke="{INK}" stroke-width="2.4"/>'
                f'<path d="M{cx - 26} {cy + 116}l8 -8h36l8 8" fill="{PAPER}" stroke="{INK}" stroke-width="1.4"/>')
    body.append("".join(f'<path d="M{cx - 2 + k * 1.6} {cy + 8}V{cy + 108}" stroke="{INK_SOFT}" stroke-width="0.4"/>' for k in range(3)))
    pan = lambda px: (f'<path d="M{px} {cy}L{px - 26} {cy + 52}M{px} {cy}L{px + 26} {cy + 52}" stroke="{INK}" stroke-width="0.8"/>'  # noqa: E731
                      f'<path d="M{px - 32} {cy + 52}q32 22 64 0z" fill="{PAPER}" stroke="{INK}" stroke-width="1.4"/>')
    c = f"{cx} {cy}"
    swing = [0, -8, 6, -3.6, 2.1, -1.1, 0.45, 0, 0]
    body.append(f'<g>{smil("transform", [f"{a} {c}" for a in swing], [0, 0.08, 0.22, 0.35, 0.47, 0.58, 0.68, 0.78, 1], 6.5, 1.8, "rotate")}'
                f'<path d="M{cx - 80} {cy}H{cx + 80}" stroke="{INK}" stroke-width="3"/>' + pan(cx - 78) + pan(cx + 78)
                + text(cx - 78, cy + 80, "this side", 12, INK, italic=True, anchor="middle")
                + text(cx + 78, cy + 80, "mirror side", 12, INK, italic=True, anchor="middle") + "</g>")
    body.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="{PAPER}" stroke="{INK}" stroke-width="1.6"/>')

    # Fig 6: small chart on ruled paper; the line draws, points land, then it all fades
    x0, y0, w, h = xs[4] + 18, 104, 180, 150
    rule = "".join(f'<path d="M{x0} {y0 + k * 10}H{x0 + w}" stroke="{RULE}" stroke-width="{0.9 if k % 5 == 0 else 0.4}"/>' for k in range(16))
    rule += "".join(f'<path d="M{x0 + k * 10} {y0}V{y0 + h}" stroke="{RULE}" stroke-width="{0.9 if k % 5 == 0 else 0.4}"/>' for k in range(19))
    body.append(f'<g class="i"{at(0.9)}>{rule}</g>')
    body.append(f'<rect x="{x0}" y="{y0 + 70}" width="{w}" height="34" fill="{PAPER_DK}"/>'
                + text(x0 + 4, y0 + 116, "noise floor", 10.5, INK_SOFT, italic=True))
    rng = random.Random(5)
    ys = [y0 + 40 + 6 * i - (i > 4) * (6 * (i - 4)) + rng.uniform(-4, 4) for i in range(12)]
    ys = [max(y0 + 50, min(v, y0 + 96)) for v in ys]
    pts = [(x0 + 10 + i * 15, ys[i]) for i in range(12)]
    band_top = [(x, y - 9) for x, y in pts]; band_bot = [(x, y + 9) for x, y in pts][::-1]
    dur6, b6 = 7.0, 2.0
    body.append(f'<clipPath id="bb"><path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in band_top + band_bot)} Z"/></clipPath>'
                f'<g clip-path="url(#bb)">' + "".join(f'<path d="M{x0 - 40 + k * 4} {y0}l40 {h}" stroke="{OXBLOOD}" stroke-width="0.6"/>' for k in range(70))
                + f'</g>')
    body.append(f'<g>{smil("opacity", [1, 1, 1, 0, 1], [0, 0.5, 0.86, 0.95, 1], dur6, b6)}'
                f'<path d="{smooth_path(pts)}" fill="none" stroke="{OXBLOOD}" stroke-width="1.8" pathLength="1" stroke-dasharray="1" stroke-dashoffset="0">'
                f'{smil("stroke-dashoffset", [0, 1, 0, 0, 0], [0, 0.001, 0.45, 0.95, 1], dur6, b6, ease=SPL)}</path>')
    for i, (x, y) in enumerate(pts):
        k = 0.45 * (i + 0.5) / 12
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{OXBLOOD}">'
                    f'{smil("r", [2.6, 0, 0, 3.6, 2.6, 2.6], [0, 0.001, k, k + 0.035, k + 0.07, 1], dur6, b6, ease=SPL_OUT)}</circle>')
    body.append("</g>")
    body.append(f'<path class="d" pathLength="1" d="M{x0} {y0}V{y0 + h}H{x0 + w}" fill="none" stroke="{INK}" stroke-width="1.2"{at(1.0)}/>')

    # pointing hands between figures, with a dot relayed along them left to right
    relay = 5.0
    for k, x in enumerate(xs[1:]):
        ax = x - 30
        s = (0.4 + 1.0 * k) / relay
        e = s + 0.55 / relay
        body.append(f'<g transform="translate({ax} 186)" class="i"{at(1.4 + 0.15 * k)}>'
                    f'<path d="M0 0h14" stroke="{INK}" stroke-width="1.2" stroke-dasharray="2 2"/>'
                    f'<path d="M14 -5l8 5-8 5z" fill="{INK}"/>'
                    f'<circle cx="-4" cy="0" r="2.6" fill="{OXBLOOD}" opacity="0">'
                    f'{smil("cx", [-4, -4, 20, 20, -4], [0, s, e, e + 0.01, 1], relay, 2.4)}'
                    f'{smil("opacity", [0, 0, 1, 1, 0, 0], [0, s, s + 0.03, e - 0.03, e, 1], relay, 2.4)}</circle></g>')
    body.append(footer(W, H))
    return svg(W, H, "\n".join(body),
               "Plate II, how it works, in five engraved figures: twenty scans, one grid, measure with dividers, "
               "a balance comparing this side with the mirror side, and a small chart with an error band.")


# --- plate III: the result, drawn from results/ -----------------------------------------
TREATMENTS = [("ivosidenib", 3.6), ("Optune", 5.6), ("vaccine", 15.6), ("TMZ ends", 16.6),
              ("pembrolizumab", 27.6), ("AutEM", 33.6)]   # months since surgery, month precision


def result() -> str:
    """Plate III from the committed, derived results table (no patient image)."""
    import csv
    root = OUT.parent / "results"
    rows = [r for r in csv.DictReader(l for l in open(root / "mri_trend_scans.csv") if not l.startswith("#"))]
    summ = {(r["scan_set"], r["measure"]): r for r in
            csv.DictReader(l for l in open(root / "mri_trend_summary.csv") if not l.startswith("#"))}
    import json
    ks = json.loads((OUT.parent / "runs" / "02_mri_trend.ks.json").read_text())
    c7 = next(c for c in ks["claims"] if c["id"] == "c7")["value"]
    sens = [r for r in c7["sensitivity"] if r["group"] not in ("healthy side", "drop one scan") and not r["main"]]
    n_alt, n_rise = len(sens), sum(r["verdict"] == "rising" for r in sens)
    f = summ[("settled, unflagged", "flair_ml_t1.8")]
    slope, lo, hi = float(f["slope_per_year"]), float(f["slope_lo"]), float(f["slope_hi"])
    mdc, med = float(f["smallest_real_change"]), float(f["median"])
    m = [float(r["months_since_surgery"]) for r in rows]
    v = {k: [float(r[f"flair_ml_t{k}"]) for r in rows] for k in ("1.6", "1.8", "2.0")}
    mir = [float(r["mirror_ml_t1.8"]) for r in rows]
    pre = [r["pre_resection"] == "True" for r in rows]
    flag = [r["flagged"] == "True" for r in rows]
    trend = [r["in_trend_unflagged"] == "True" for r in rows]

    W, H = 1280, 580
    body = [paper(W, H, seed=21)]
    body.append(text(40, 62, "PLATE III · THE RESULT", 14, INK_SOFT, extra=f' letter-spacing="3.5" class="r"{at(0.1)}'))
    body.append(text(40, 102, "Near the cavity, a slow rise that no two scans show on their own", 28, INK, bold=True,
                     extra=f' class="r"{at(0.25, 1.2)}'))
    x0, y0, w, h = 86, 140, 740, 320
    mlo, mhi, vmax = -1.5, 36.0, 40.0
    X = lambda mm: x0 + (mm - mlo) / (mhi - mlo) * w   # noqa: E731
    Y = lambda ml: y0 + h - ml / vmax * h               # noqa: E731

    grid = "".join(f'<path d="M{x0} {Y(k):.1f}H{x0 + w}" stroke="{RULE}" stroke-width="{0.9 if k % 10 == 0 else 0.35}"/>' for k in range(0, 41, 2))
    grid += "".join(f'<path d="M{X(k):.1f} {y0}V{y0 + h}" stroke="{RULE}" stroke-width="{0.9 if k % 6 == 0 else 0.35}"/>' for k in range(0, 37, 1))
    body.append(f'<g class="i"{at(0.4, 1.4)}>{grid}</g>')
    body.append(f'<rect x="{x0}" y="{y0}" width="{X(5.9) - x0:.1f}" height="{h}" fill="{PAPER_DK}" opacity="0.8" class="i"{at(0.6)}/>')
    body.append(text(x0, y0 + h + 38, "shaded: the first six months, settling after surgery and radiation, left out of the trend",
                     12, INK_SOFT, italic=True, extra=f' class="i"{at(0.9)}'))
    for k, (name, mm) in enumerate(TREATMENTS):
        x = X(mm)
        body.append(f'<path class="i" d="M{x:.1f} {y0 + h}V{y0 + 4}" stroke="{INK_SOFT}" stroke-width="0.9" stroke-dasharray="2 4"{at(0.8 + 0.08 * k)}/>')
        body.append(text(x + 4, y0 + 8, name, 11.5, INK_SOFT, italic=True,
                         extra=f' transform="rotate(90 {x + 4:.1f} {y0 + 8})" class="i"{at(0.9 + 0.08 * k)}'))
    body.append(f'<path class="d" pathLength="1" d="M{X(0):.1f} {y0 + h}V{y0}" stroke="{INK}" stroke-width="1.2"{at(0.7, 0.8)}/>'
                + text(X(0) + 4, y0 + 8, "surgery", 11.5, INK, italic=True, extra=f' transform="rotate(90 {X(0) + 4:.1f} {y0 + 8})" class="i"{at(0.8)}'))

    # bars: the result at cut-offs 1.6 to 2.0, growing out from each point
    for i in range(len(rows)):
        body.append(f'<path class="g" d="M{X(m[i]):.1f} {Y(v["2.0"][i]):.1f}V{Y(v["1.6"][i]):.1f}" stroke="{OXBLOOD}" '
                    f'stroke-width="3.2" opacity="0.4"{at(1.3 + 0.06 * i)}/>')
    # the healthy side, near zero
    body.append(f'<path class="i" d="M{" L".join(f"{X(a):.1f} {Y(b):.1f}" for a, b in zip(m, mir))}" fill="none" '
                f'stroke="{INK_SOFT}" stroke-width="1.1" stroke-dasharray="4 3"{at(2.2, 1.2)}/>')
    # the series itself: straight segments between real points, no smoothing
    post_i = [i for i in range(len(rows)) if not pre[i]]
    series = " L".join(f"{X(m[i]):.1f} {Y(v['1.8'][i]):.1f}" for i in post_i)
    body.append(f'<path class="d" pathLength="1" d="M{series}" '
                f'fill="none" stroke="{OXBLOOD}" stroke-width="1.6" opacity="0.8"{at(1.6, 2.4)}/>')
    span = m[post_i[-1]] - m[post_i[0]]
    for i in range(len(rows)):
        x, y = X(m[i]), Y(v["1.8"][i])
        d = 1.6 + 2.4 * max(0.0, (m[i] - m[post_i[0]]) / span) if not pre[i] else 1.3
        fill = f'fill="{PAPER}" stroke="{OXBLOOD}" stroke-width="1.6"' if pre[i] else f'fill="{OXBLOOD}"'
        body.append(f'<circle class="p" cx="{x:.1f}" cy="{y:.1f}" r="4.4" {fill}{at(d)}/>')
        if flag[i]:
            body.append(f'<circle class="p" cx="{x:.1f}" cy="{y:.1f}" r="9" fill="none" stroke="{OCHRE}" stroke-width="1.8"{at(d + 0.35)}/>')
    # the trend over the settled, unflagged scans
    tm = [m[i] for i in range(len(rows)) if trend[i]]
    mm_med = sorted(tm)[len(tm) // 2 - 1: len(tm) // 2 + 1]
    mid_m = sum(mm_med) / len(mm_med)
    ya, yb = med + slope / 12 * (min(tm) - mid_m), med + slope / 12 * (max(tm) - mid_m)
    body.append(f'<path class="d" pathLength="1" d="M{X(min(tm)):.1f} {Y(ya):.1f}L{X(max(tm)):.1f} {Y(yb):.1f}" '
                f'stroke="{INK}" stroke-width="1.5"{at(4.3, 1.2)}/>')
    body.append(f'<g class="r"{at(5.0)}>' + text(X(7.2), Y(25), f"+{slope:.1f} mL a year", 17, INK, bold=True)
                + text(X(7.2), Y(25) + 18, f"95% interval +{lo:.1f} to +{hi:.1f}", 13, INK_SOFT, italic=True) + "</g>")

    # axes and labels
    body.append(f'<path class="d" pathLength="1" d="M{x0} {y0}V{y0 + h}H{x0 + w}" fill="none" stroke="{INK}" stroke-width="1.4"{at(0.3, 1.2)}/>')
    for k in range(0, 41, 10):
        body.append(text(x0 - 8, Y(k) + 4, str(k), 12, INK_SOFT, anchor="end", extra=f' class="i"{at(0.6)}'))
    for k in range(0, 37, 6):
        body.append(text(X(k), y0 + h + 18, str(k), 12, INK_SOFT, anchor="middle", extra=f' class="i"{at(0.6)}'))
    body.append(text(x0 + w, y0 + h + 38, "months since surgery", 13, INK_SOFT, italic=True, anchor="end", extra=f' class="i"{at(0.7)}'))
    body.append(text(x0 - 46, y0 + h / 2, "bright FLAIR near the cavity (mL)", 13, OXBLOOD, italic=True, anchor="middle",
                     extra=f' transform="rotate(-90 {x0 - 46} {y0 + h / 2})" class="i"{at(0.7)}'))

    # ledger of the checks, inked in one by one; the failed one gets stamped
    lx, ly = 880, 140
    body.append(f'<rect class="d" pathLength="1" x="{lx}" y="{ly}" width="360" height="392" fill="none" stroke="{INK}" stroke-width="0.9"{at(0.5, 1.2)}/>'
                f'<path class="d" pathLength="1" d="M{lx} {ly + 44}H{lx + 360}" stroke="{INK}" stroke-width="0.6"{at(0.9, 0.8)}/>'
                + text(lx + 18, ly + 30, "Can we break it?", 20, INK, bold=True, extra=f' class="r"{at(0.8)}'))
    items = [("ok", "Healthy side reads near zero", "at most 0.45 mL on every scan"),
             ("no", "Healthy side stays flat", "it drifts up too, at a ninth of the rate"),
             ("ok", f"{n_alt} other reasonable choices", f"same slope; {n_alt - n_rise} too wide to call"),
             ("ok", "Shuffle the scan order", f"this steep by chance: {c7['shuffle_p']:.1%} of the time"),
             ("ok", "No jump between two scans", f"none passes the {mdc:.1f} mL bar, as reports say"),
             ("?", "The data lab's own volumes", "rank the scans alike, trend the other way")]
    for i, (mark, a, b) in enumerate(items):
        y = ly + 80 + i * 48
        d = 5.4 + 0.45 * i
        body.append(f'<rect x="{lx + 18}" y="{y - 14}" width="16" height="16" fill="none" stroke="{INK}" stroke-width="1.3"/>'
                    + text(lx + 46, y, a, 17, INK, extra=f' class="r"{at(d - 0.25)}')
                    + text(lx + 46, y + 20, b, 13.5, INK_SOFT, italic=True, extra=f' class="r"{at(d - 0.15)}'))
        if mark == "ok":
            body.append(f'<path class="d" pathLength="1" d="M{lx + 19} {y - 7}l6 7 11-15" fill="none" stroke="{VERDIGRIS}" '
                        f'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"{at(d, 0.45)}/>')
        elif mark == "no":
            body.append(f'<g class="t"{at(d)}><path d="M{lx + 18} {y - 16}l17 18M{lx + 35} {y - 16}l-17 18" stroke="{PLUM}" '
                        f'stroke-width="2.8" stroke-linecap="round"/></g>')
        else:
            body.append(text(lx + 21, y, "?", 18, OCHRE, bold=True, extra=f' class="p"{at(d)}'))
    body.append(text(lx + 18, ly + 376, "Water movement (ADC) near the cavity: no trend.", 13, INDIGO, italic=True,
                     extra=f' class="r"{at(7.8)}'))

    body.append(text(34, H - 28, "Fig. 7. Bright FLAIR within 40 mm of the cavity at cut-off 1.8 (bars: 1.6 to 2.0). "
                     "Dashed: the mirror spot on the healthy side. Rings: lower-quality scans.", 12, INK_SOFT, italic=True))
    body.append(footer(W, H))
    return svg(W, H, "\n".join(body),
               f"Plate III, the result: bright FLAIR volume near the cavity across 20 scans, falling after surgery "
               f"and then rising slowly at about {slope:.1f} mL a year, with a ledger of checks: four passed, "
               f"one failed (the healthy side drifts up a little), one open.")


if __name__ == "__main__":
    for name, fn in (("banner", banner), ("how-it-works", how_it_works), ("result", result)):
        (OUT / f"{name}.svg").write_text(fn())
        print("wrote", name)
